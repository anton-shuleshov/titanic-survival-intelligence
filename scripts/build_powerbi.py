"""Build the native Titanic PBIP from frozen research exports.
The model embeds CSV snapshots; Desktop acceptance is separate.
"""
import base64,csv,io,json
from pathlib import Path
from uuid import uuid5,NAMESPACE_URL
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"powerbi/Titanic"
REPORT=OUT/"Titanic.Report"
DEFINITION=REPORT/"definition"
MODEL=OUT/"Titanic.SemanticModel"
SCHEMA="https://developer.microsoft.com/json-schemas/fabric/item/report/"
DATA=ROOT/"powerbi/data"
def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def uid(s):
    return str(uuid5(NAMESPACE_URL,"titanic-survival-intelligence/"+s))
def table(name,file=None,text=(),ints=(),records=None):
    if records is not None:
        buf=io.StringIO(newline="")
        w=csv.DictWriter(buf,fieldnames=list(records[0]))
        w.writeheader(); w.writerows(records)
        raw=buf.getvalue()
    else:
        raw=(DATA/file).read_text(encoding="utf-8-sig")
    reader=csv.DictReader(io.StringIO(raw)); fields=reader.fieldnames; rows=list(reader)
    assert rows and fields and len(fields)==len(set(fields)),name
    cols=[]; types=[]
    for f in fields:
        typ="string" if f in text else "int64" if f in ints else "double"
        mt="type text" if typ=="string" else "Int64.Type" if typ=="int64" else "type number"
        if typ!="string":
            for row in rows:
                if row[f] not in ("",None):
                    number=float(row[f])
                    if typ=="int64": assert number.is_integer(),(name,f)
        cols.append({"name":f,"dataType":typ,"sourceColumn":f,"summarizeBy":"none","lineageTag":uid(name+"/"+f)})
        types.append('{"'+f+'",'+mt+'}')
    encoded=base64.b64encode(raw.encode("utf-8")).decode("ascii")
    binary=" & ".join('"'+encoded[i:i+8000]+'"' for i in range(0,len(encoded),8000))
    expr=["let",
        '    Source = Csv.Document(Binary.FromText('+binary+', BinaryEncoding.Base64), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
        "    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
        '    Clean = Table.ReplaceValue(Headers,"",null,Replacer.ReplaceValue,Table.ColumnNames(Headers)),',
        "    Typed = Table.TransformColumnTypes(Clean, {"+",".join(types)+'},"en-US")',
        "in Typed"]
    return {"name":name,"lineageTag":uid(name),"columns":cols,
        "partitions":[{"name":name,"mode":"import","source":{"type":"m","expression":expr}}]}
F="FactPassenger"
fact=table(F,"FactPassenger.csv",("sex","embarked","family_band","age_band"),
    ("passenger_id","pclass","sibsp","parch","survived","ticket_group","ticket_size","family_size","cabin_recorded","age_missing"))
dimclass=table("DimClass","DimClass.csv",("class_name",),("pclass",))
dimticket=table("DimTicket","DimTicket.csv",(),("ticket_group","listed_members","distinct_fares"))
dimport=table("DimPort",text=("PortCode","PortName"),records=[
    {"PortCode":"S","PortName":"Southampton","Latitude":50.9,"Longitude":-1.4},
    {"PortCode":"C","PortName":"Cherbourg","Latitude":49.64,"Longitude":-1.62},
    {"PortCode":"Q","PortName":"Queenstown / Cobh","Latitude":51.85,"Longitude":-8.3}])
ml=json.loads((ROOT/"outputs/ml_results.json").read_text())
net=json.loads((ROOT/"outputs/network_summary.json").read_text())
dep=json.loads((ROOT/"outputs/ticket_dependence.json").read_text())
summary=table("HoldoutSummary",text=("SelectedModel",),ints=("TestRows","TicketOverlap"),
 records=[{"SelectedModel":ml["selected_model"],"TestRows":ml["test_n"],"TicketOverlap":ml["ticket_overlap"],
           "TestAUC":ml["test_auc"],"TestAccuracy":ml["test_accuracy"]}])
network=table("NetworkSummary",ints=("GraphEdges","GraphComponents","SharedPairs"),
 records=[{"GraphEdges":net["edges"],"GraphComponents":net["components"],"SharedPairs":dep["pairs"],
           "ObservedConcordance":dep["observed_concordance"],"RandomizedConcordance":dep["permutation_mean"]}])
nodes=json.loads((ROOT/"outputs/network_local.json").read_text())["nodes"]
sizes=Counter(Counter(n["component"] for n in nodes).values())
comp=table("ComponentSizes",ints=("ComponentSize","ComponentCount"),records=[{"ComponentSize":k,"ComponentCount":v} for k,v in sorted(sizes.items())])
# Use integer percentage-point keys, avoiding floating-point cutoff comparisons.
cutoff_rows=[]
with (DATA/"thresholds.csv").open(encoding="utf-8") as f:
    for row in csv.DictReader(f):
        cutoff_rows.append({"CutoffKey":round(float(row["threshold"])*100),
            "Cutoff":float(row["threshold"]),"TrueNegativeCount":int(row["tn"]),
            "FalsePositiveCount":int(row["fp"]),"FalseNegativeCount":int(row["fn"]),
            "TruePositiveCount":int(row["tp"]),"AccuracyValue":row["accuracy"],
            "PrecisionValue":row["precision"],"RecallValue":row["recall"],"FalsePositiveRateValue":row["fpr"]})
assert [row["CutoffKey"] for row in cutoff_rows]==list(range(101))
assert all(sum(row[k] for k in ("TrueNegativeCount","FalsePositiveCount","FalseNegativeCount","TruePositiveCount"))==ml["test_n"] for row in cutoff_rows)
assert [cutoff_rows[50][k] for k in ("TrueNegativeCount","FalsePositiveCount","FalseNegativeCount","TruePositiveCount")]==[144,19,39,61]
curve=table("DecisionCurve",ints=("CutoffKey","TrueNegativeCount","FalsePositiveCount","FalseNegativeCount","TruePositiveCount"),records=cutoff_rows)
selector=table("CutoffSelection",text=("CutoffLabel",),ints=("SelectionKey",),records=[
    {"SelectionKey":k,"CutoffLabel":f"{k/100:.2f}"} for k in range(101)])
tables=[fact,dimclass,dimticket,dimport,
 table("ModelCV","model_comparison.csv",("model",)),
 table("Calibration","calibration.csv",("bin",),("n",)),
 curve,selector,
 table("Subgroups","subgroup_errors.csv",("dimension","group"),("n","positives","negatives")),
 table("HistoricalContext","historical_context.csv",("group",),("n","survived")),
 table("BoatRecords","boat_records.csv",("boat",),("design_capacity_british_inquiry","passenger_records_mentioning","single_label_records","multi_label_records")),
 table("Imputation","imputation_sensitivity.csv",("variant",)),
 table("Explainability","linear_shap.csv",("block",)),summary,network,comp]
by_name={t["name"]:t for t in tables}
def add(entity,name,expr,fmt="0.0"):
    by_name[entity].setdefault("measures",[]).append({"name":name,"expression":expr,"formatString":fmt,"lineageTag":uid("measure/"+name)})
formats={"Passengers":"#,0","Recorded Survivors":"#,0","Survival Rate":"0.0%","Known Age Rate":"0.0%","Cabin Coverage":"0.0%",
 "Passenger Row Fare Sum":"£#,0.00","Ticket Fare Min Scenario":"£#,0.00","Ticket Fare Max Scenario":"£#,0.00","Distinct Ticket Fare Scenario":"£#,0.00"}
for line in (ROOT/"powerbi/measures.dax").read_text(encoding="utf-8").splitlines():
    if not line.strip() or line.startswith("//"): continue
    name,expr=line.split("=",1); name=name.strip()
    add(F,name,expr.strip(),formats.get(name,"0.0"))
for name,expr,fmt in [
 ("Recorded non-survivors","[Passengers] - [Recorded Survivors]","#,0"),
 ("Unique tickets","DISTINCTCOUNT(FactPassenger[ticket_group])","#,0"),
 ("Median recorded fare","MEDIAN(FactPassenger[fare])","£#,0.00"),
 ("Fare inflation factor","DIVIDE([Passenger Row Fare Sum],[Distinct Ticket Fare Scenario])","0.00"),
 ("Missing age records","[Passengers] - COUNT(FactPassenger[age])","#,0"),
 ("Missing cabin records","[Passengers] - SUM(FactPassenger[cabin_recorded])","#,0"),
 ("Mapped passenger count",'IF(HASONEVALUE(DimPort[PortCode]) && NOT ISBLANK(SELECTEDVALUE(DimPort[PortCode])), [Passengers])',"#,0"),
 ("Mapped survival rate",'IF(HASONEVALUE(DimPort[PortCode]) && NOT ISBLANK(SELECTEDVALUE(DimPort[PortCode])), [Survival Rate])',"0.0%")]:
    add(F,name,expr,fmt)
def selected(entity,name,col,fmt="0.0"):
    add(entity,name,f"SELECTEDVALUE('{entity}'[{col}])",fmt)
for entity,items in [
 ("ModelCV",[("CV ROC AUC","cv_auc","0.000"),("CV accuracy","cv_accuracy","0.0%"),("CV F1","cv_f1","0.000")]),
 ("HoldoutSummary",[("Holdout ROC AUC","TestAUC","0.000"),("Holdout accuracy","TestAccuracy","0.0%"),("Holdout records","TestRows","#,0"),("Holdout ticket overlap","TicketOverlap","#,0")]),
 ("NetworkSummary",[("Graph edges total","GraphEdges","#,0"),("Connected components total","GraphComponents","#,0"),("Shared-ticket pairs","SharedPairs","#,0"),("Observed pair concordance","ObservedConcordance","0.0%"),("Randomized pair concordance","RandomizedConcordance","0.0%")]),
 ("ComponentSizes",[("Components of this size","ComponentCount","#,0")]),
 ("DecisionCurve",[("Threshold accuracy","AccuracyValue","0.0%"),("Threshold precision","PrecisionValue","0.0%"),("Threshold recall","RecallValue","0.0%"),("Threshold false positive rate","FalsePositiveRateValue","0.0%")]),
 ("Calibration",[("Calibration observed rate","observed","0.0%"),("Calibration mean prediction","mean_probability","0.0%"),("Calibration bin count","n","#,0")]),
 ("Explainability",[("Mean absolute SHAP log odds","mean_abs_log_odds","0.000")]),
 ("Imputation",[("Imputation CV AUC","cv_auc","0.000")]),
 ("HistoricalContext",[("Historical group survival","rate","0.0%"),("Historical group records","n","#,0")]),
 ("BoatRecords",[("Design capacity","design_capacity_british_inquiry","#,0"),("Records mentioning boat","passenger_records_mentioning","#,0")])]:
    for name,col,fmt in items: selected(entity,name,col,fmt)
for name,col in [("True negatives at threshold","TrueNegativeCount"),("False positives at threshold","FalsePositiveCount"),("False negatives at threshold","FalseNegativeCount"),("True positives at threshold","TruePositiveCount")]:
    add("DecisionCurve",name,f"VAR CutoffId = SELECTEDVALUE('CutoffSelection'[SelectionKey], 50) RETURN CALCULATE(MAX('DecisionCurve'[{col}]), FILTER(ALL('DecisionCurve'), 'DecisionCurve'[CutoffKey] = CutoffId))","#,0")
# Exact count display for large card values; numeric measures remain available for charts.
add(F,"Passenger count label",'FORMAT([Passengers], "#,0")')
add(F,"Missing cabin count label",'FORMAT([Missing cabin records], "#,0")')
for name,col,fmt in [("Subgroup accuracy","accuracy","0.0%"),("Subgroup recall","tpr","0.0%"),("Subgroup FPR","fpr","0.0%"),("Subgroup records","n","#,0")]:
    add("Subgroups",name,f'IF(ISFILTERED(Subgroups[dimension]), SELECTEDVALUE(Subgroups[{col}]), CALCULATE(SELECTEDVALUE(Subgroups[{col}]), Subgroups[dimension]="sex"))',fmt)
columns={c["name"].casefold() for t in tables for c in t["columns"]}
measure_names=[m["name"].casefold() for t in tables for m in t.get("measures",[])]
assert len(measure_names)==len(set(measure_names))
assert not (set(measure_names)&columns),set(measure_names)&columns
passengers=list(csv.DictReader((DATA/"FactPassenger.csv").open(encoding="utf-8")))
tickets=list(csv.DictReader((DATA/"DimTicket.csv").open(encoding="utf-8")))
assert len(passengers)==1309 and sum(int(r["survived"]) for r in passengers)==500
assert len(tickets)==929 and {r["ticket_group"] for r in passengers}=={r["ticket_group"] for r in tickets}
assert sum(int(r["listed_members"]) for r in tickets)==1309
assert sum(sizes.values())==net["components"] and sum(k*v for k,v in sizes.items())==1309
rels=[{"name":uid("rel"+dim),"fromTable":F,"fromColumn":fk,
       "toTable":dim,"toColumn":pk,"crossFilteringBehavior":"oneDirection"}
      for dim,fk,pk in [("DimClass","pclass","pclass"),("DimTicket","ticket_group","ticket_group"),("DimPort","embarked","PortCode")]]
save(MODEL/"definition.pbism",{"version":"1.0","settings":{}})
save(MODEL/"model.bim",{"name":"Titanic","compatibilityLevel":1550,
 "model":{"culture":"en-US","defaultPowerBIDataSourceVersion":"powerBI_V3","tables":tables,"relationships":rels,
 "annotations":[{"name":"PBI_QueryOrder","value":json.dumps([t["name"] for t in tables])}]}})
save(OUT/"Titanic.pbip",{"version":"1.0","artifacts":[{"report":{"path":"Titanic.Report"}}],"settings":{"enableAutoRecovery":True}})
save(REPORT/"definition.pbir",{"version":"4.0","datasetReference":{"byPath":{"path":"../Titanic.SemanticModel"}}})
save(DEFINITION/"version.json",{"$schema":SCHEMA+"definition/versionMetadata/1.0.0/schema.json","version":"2.0.0"})
for folder,item_type in [(REPORT,"Report"),(MODEL,"SemanticModel")]:
    save(folder/".platform",{"$schema":"https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
         "metadata":{"type":item_type,"displayName":"Titanic"},"config":{"version":"2.0","logicalId":uid(item_type)}})
base_theme=json.loads((ROOT/"powerbi/resources/CY26SU05.json").read_text(encoding="utf-8"))
base_theme["dataColors"]=["#244760","#237E79","#B18448","#758598","#B6C4CE","#A64E49"]
save(REPORT/"StaticResources/SharedResources/BaseThemes/CY26SU05.json",base_theme)
save(DEFINITION/"report.json",{"$schema":SCHEMA+"definition/report/3.3.0/schema.json",
 "themeCollection":{"baseTheme":{"name":"CY26SU05","reportVersionAtImport":{"visual":"2.9.0","report":"3.3.0","page":"2.3.1"},"type":"SharedResources"}},
 "resourcePackages":[{"name":"SharedResources","type":"SharedResources","items":[{"name":"CY26SU05","path":"BaseThemes/CY26SU05.json","type":"BaseTheme"}]}]})
def field(entity, prop, kind="Column"):
    return {"field":{kind:{"Expression":{"SourceRef":{"Entity":entity}},"Property":prop}},
            "queryRef":entity+"."+prop,"nativeQueryRef":prop,"active":True}
def measure(name, entity="FactPassenger"):
    return field(entity,name,"Measure")
# Presentation layout follows the PBIR conventions from a Desktop-saved report.
def literal(value):
    return {"expr":{"Literal":{"Value":value}}}
def color(value):
    return {"solid":{"color":literal("'"+value+"'")}}
def background(value):
    return [{"properties":{"show":literal("true"),"color":color(value),
                           "transparency":literal("0D")}}]
def container(title):
    return {"title":[{"properties":{"show":literal("true"),
                    "text":literal("'"+title.replace("'","''")+"'"),
                    "alignment":literal("'left'"),"fontColor":color("#193344"),
                    "fontSize":literal("13D")}}],
            "background":background("#FFFFFF"),
            "border":[{"properties":{"show":literal("true"),"color":color("#CCDCE0"),
                                      "radius":literal("8D")}}]}
def visual(page, number, kind, x,y,w,h, roles, title):
    name = uid(page+str(number)).replace("-","")[:20]
    obj = {"$schema":SCHEMA+"definition/visualContainer/2.9.0/schema.json",
           "name":name,"position":{"x":x,"y":y,"width":w,"height":h,"z":number*1000,
                                    "tabOrder":number*1000},
           "visual":{"visualType":kind,"query":{"queryState":{
               role:{"projections":fields} for role,fields in roles.items()}},
               "drillFilterOtherVisuals":True,
               "visualContainerObjects":container(title)}}
    if kind=="slicer":
        obj["visual"]["objects"]={"data":[{"properties":{"mode":literal("'Dropdown'")}}]}
        if roles["Values"][0]["field"]["Column"]["Expression"]["SourceRef"]["Entity"]=="CutoffSelection":
            obj["visual"]["objects"]["selection"]=[{"properties":{"singleSelect":literal("true")}}]
    save(DEFINITION/"pages"/page/"visuals"/name/"visual.json",obj)
def text_box(page, number, x,y,w,h, content, size, fg, bg, bold=False):
    name=uid(page+str(number)).replace("-","")[:20]
    style={"fontSize":str(size)+"pt","color":fg}
    if bold:
        style["fontWeight"]="bold"
    save(DEFINITION/"pages"/page/"visuals"/name/"visual.json",{
        "$schema":SCHEMA+"definition/visualContainer/2.9.0/schema.json",
        "name":name,"position":{"x":x,"y":y,"width":w,"height":h,"z":number*1000,"tabOrder":number*1000},
        "visual":{"visualType":"textbox","objects":{"general":[{"properties":{
            "paragraphs":[{"textRuns":[{"value":content,"textStyle":style}],
                           "horizontalTextAlignment":"left"}]}}]},
            "drillFilterOtherVisuals":True,"visualContainerObjects":{"background":background(bg)}}})
def page(name,label,headline,instructions):
    key = uid(name).replace("-","")[:20]
    save(DEFINITION/"pages"/key/"page.json", {
        "$schema":SCHEMA+"definition/page/2.1.0/schema.json","name":key,
        "displayName":label,"displayOption":"FitToPage","height":720,"width":1280,
        "objects":{"background":[{"properties":{"color":color("#F1F4F5"),
                                                  "transparency":literal("0D")}}]}})
    text_box(key,90,20,16,1240,56,headline,23,"#FFFFFF","#193344",True)
    text_box(key,91,20,78,1240,40,instructions,12,"#315568","#E8EEF0")
    text_box(key,92,20,680,1240,28,"SOURCE: Inholland passenger extract / reproducible research outputs | Historical analysis, not a causal model.",10,"#48616C","#F1F4F5")
    return key
def slicer(p,n,entity,prop,x,y,w,h,title):
    visual(p,n,"slicer",x,y,w,h,{"Values":[field(entity,prop)]},title)
def cards(p,items,y=235,h=145):
    step=1240/len(items)
    for i,(name,entity,title) in enumerate(items,10):
        visual(p,i,"cardVisual",20+(i-10)*step,y,step-14,h,{"Data":[measure(name,entity)]},title)
def chart(p,n,kind,x,y,w,h,entity,col,series,title,legend=None):
    roles={"Category":[field(entity,col)],"Y":[measure(name,table) for name,table in series]}
    if legend: roles["Series"]=[field(*legend)]
    visual(p,n,kind,x,y,w,h,roles,title)
def filters(p):
    slicer(p,1,"DimClass","class_name",20,130,610,90,"Passenger class")
    slicer(p,2,F,"sex",650,130,610,90,"Recorded sex")
def rank(p,n,x,y,w,h,entity,col,series,title):
    chart(p,n,"clusteredBarChart",x,y,w,h,entity,col,series,title)
def col(p,n,x,y,w,h,entity,col,series,title,legend=None):
    chart(p,n,"clusteredColumnChart",x,y,w,h,entity,col,series,title,legend)
overview=page("overview","Overview","01  |  TITANIC — BEYOND THE NUMBERS",
              "Passenger teaching extract • 1,309 records, 929 ticket labels • Filter class or recorded sex.")
filters(overview)
cards(overview,[("Passenger count label",F,"Passenger records"),("Recorded Survivors",F,"Recorded survivors"),
                ("Survival Rate",F,"Observed survival"),("Unique tickets",F,"Distinct ticket labels")])
col(overview,3,20,395,610,269,"DimClass","class_name",[("Passengers",F),("Recorded Survivors",F)],"Passenger records and survivors by class")
col(overview,4,650,395,610,269,F,"sex",[("Survival Rate",F)],"Observed survival by recorded sex")
dem=page("demographics","Inequality","02  |  SOCIAL INEQUALITY & DEMOGRAPHICS",
         "Descriptive associations, not causal estimates • Unknown ages remain a separate group.")
filters(dem)
col(dem,3,20,235,610,205,"DimClass","class_name",[("Survival Rate",F)],"Survival rate by class and sex",(F,"sex"))
col(dem,4,20,450,610,214,F,"age_band",[("Passengers",F)],"Passenger age groups (including unknown)")
col(dem,5,650,235,610,429,F,"age_band",[("Survival Rate",F)],"Survival by age group")
# Country outlines are proxies for their respective ports, not passenger origins.
geodata=json.loads((ROOT/"data/reference/natural-earth-europe.json").read_text())
country_codes={"United Kingdom":"S","France":"C","Ireland":"Q"}
arcs=[]; geoms=[]
def ring_arc(ring,outer):
    ring=list(ring)
    assert len(ring)>=4 and ring[0]==ring[-1]
    area=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(ring,ring[1:]))
    if (outer and area>0) or (not outer and area<0): ring.reverse()
    idx=len(arcs); arcs.append(ring)
    return [idx]
def polygon_arcs(poly):
    return [ring_arc(ring,i==0) for i,ring in enumerate(poly)]
for f in geodata:
    country=f["properties"]["name"]
    if country not in country_codes: continue
    code=country_codes[country]; g=f["geometry"]
    a=polygon_arcs(g["coordinates"]) if g["type"]=="Polygon" else [polygon_arcs(p) for p in g["coordinates"]]
    geoms.append({"type":g["type"],"arcs":a,"id":code,"properties":{"name":code}})
assert {g["id"] for g in geoms}=={"S","C","Q"}
mapfile="embarkation_country_outlines.json"
save(REPORT/"StaticResources/RegisteredResources"/mapfile,
     {"type":"Topology","objects":{"embarkation":{"type":"GeometryCollection","geometries":geoms}},"arcs":arcs})
rp=DEFINITION/"report.json"; meta=json.loads(rp.read_text())
meta["resourcePackages"].append({"name":"RegisteredResources","type":"RegisteredResources","items":[{"name":mapfile,"path":mapfile,"type":"ShapeMap"}]})
save(rp,meta)
def shape_map(p,n,x,y,w,h,metric,title):
    visual(p,n,"shapeMap",x,y,w,h,{"Category":[field("DimPort","PortCode")],
      "Value":[measure(metric)],"Tooltips":[field("DimPort","PortName"),measure("Mapped passenger count"),measure("Mapped survival rate")]},title)
    path=DEFINITION/"pages"/p/"visuals"/uid(p+str(n)).replace("-","")[:20]/"visual.json"
    o=json.loads(path.read_text())
    o["visual"]["objects"]={
      "shape":[{"properties":{"datasourceType":literal("'file_upload'"),"mapUrl":literal("''"),
          "map":{"geoJson":{"type":literal("'packaged'"),"name":literal("'"+mapfile+"'"),
                "content":{"expr":{"ResourcePackageItem":{"PackageName":"RegisteredResources","PackageType":1,"ItemName":mapfile}}}}}}}],
      "dataPoint":[{"properties":{"fillRule":{"linearGradient2":{
          "min":{"color":literal("'minColor'")},"max":{"color":literal("'maxColor'")}}}}}]}
    save(path,o)
geo=page("geography","Embarkation maps","03  |  EMBARKATION GEOGRAPHY",
         "Country outlines encode the respective port, NOT nationality, origin or the voyage route.")
filters(geo)
shape_map(geo,3,20,235,400,330,"Mapped passenger count","Southampton / Cherbourg / Cobh | counts")
shape_map(geo,4,440,235,400,330,"Mapped survival rate","Same ports | survival rate")
rank(geo,5,860,235,400,330,"DimPort","PortName",[("Mapped passenger count",F)],"Passenger count by embarkation port")
text_box(geo,93,20,580,1240,84,"Natural Earth modern outlines (1:110m). Two unknown-port records are excluded from the geographic shapes. For port marker locations, use the separate interactive website map.",12,"#315568","#E8EEF0")
econ=page("economics","Ticket economics","04  |  TICKET ECONOMICS & ANALYTICAL GRAIN",
          "Fare scenarios reflect the selected records, not verified historical revenue. Ticket identifiers are anonymous.")
filters(econ)
cards(econ,[("Passenger Row Fare Sum",F,"Passenger-row fare sum"),("Distinct Ticket Fare Scenario",F,"Distinct ticket / fare sum"),
            ("Fare inflation factor",F,"Row vs distinct ratio"),("Median recorded fare",F,"Median recorded fare")])
col(econ,3,20,395,610,269,"DimClass","class_name",[("Passenger Row Fare Sum",F),("Distinct Ticket Fare Scenario",F)],"Fare aggregation scenarios by class")
col(econ,4,650,395,610,269,"DimClass","class_name",[("Median recorded fare",F)],"Median recorded fare by class")
groups=page("groups","Groups & networks","05  |  FAMILY, TICKETS & NETWORK STRUCTURE",
            "Network figures describe full-sample shared-ticket / cabin proxies, not verified family relationships.")
cards(groups,[("Graph edges total","NetworkSummary","Graph edges"),("Connected components total","NetworkSummary","Connected components"),
              ("Observed pair concordance","NetworkSummary","Shared-ticket agreement"),("Randomized pair concordance","NetworkSummary","Conditional null mean")],130,140)
col(groups,3,20,285,610,180,F,"family_band",[("Survival Rate",F)],"Observed survival by listed family size")
col(groups,4,20,480,610,184,F,"ticket_size",[("Survival Rate",F)],"Survival by listed ticket-group size")
col(groups,5,650,285,610,379,"ComponentSizes","ComponentSize",[("Components of this size","ComponentSizes")],"Full graph component-size distribution")
quality=page("quality","Data quality","06  |  DOCUMENTATION & MISSING-DATA BIAS",
             "Missingness reflects documentation, not proof of an individual's circumstances.")
filters(quality)
cards(quality,[("Known Age Rate",F,"Age recorded"),("Cabin Coverage",F,"Cabin recorded"),("Missing age records",F,"Missing age"),("Missing cabin count label",F,"Missing cabin")])
col(quality,3,20,395,610,269,"DimClass","class_name",[("Known Age Rate",F),("Cabin Coverage",F)],"Documentation coverage by class")
col(quality,4,650,395,610,269,F,"age_missing",[("Survival Rate",F)],"Survival by age missingness (0 known; 1 missing)")
model=page("model","Model validation","07  |  GROUPED MACHINE-LEARNING VALIDATION",
           "Frozen model outputs; no retraining in Power BI. Grouped training CV and separate ticket-held-out test.")
cards(model,[("Holdout ROC AUC","HoldoutSummary","Ticket-held-out ROC AUC"),("Holdout accuracy","HoldoutSummary","Holdout accuracy"),
             ("Holdout records","HoldoutSummary","Holdout records"),("Holdout ticket overlap","HoldoutSummary","Ticket-group overlap")],130,140)
rank(model,3,20,285,610,379,"ModelCV","model",[("CV ROC AUC","ModelCV")],"Candidate models | grouped training CV")
rank(model,4,650,285,610,379,"Imputation","variant",[("Imputation CV AUC","Imputation")],"Sensitivity to age and imputation choices")
threshold=page("threshold","Threshold lab","08  |  CLASSIFICATION THRESHOLD LAB",
               "Frozen 263-record holdout. Default confusion counts use threshold 0.50. Select one threshold to update counts.")
slicer(threshold,1,"CutoffSelection","CutoffLabel",20,130,610,90,"Classification threshold")
text_box(threshold,93,650,130,610,90,"Select one threshold for counts. The trade-off chart always shows all 101 points; no or multiple selections use 0.50.",12,"#315568","#E8EEF0")
cards(threshold,[("True negatives at threshold","DecisionCurve","True negatives"),("False positives at threshold","DecisionCurve","False positives"),
                 ("False negatives at threshold","DecisionCurve","False negatives"),("True positives at threshold","DecisionCurve","True positives")])
chart(threshold,3,"lineChart",20,395,610,269,"DecisionCurve","Cutoff",[(m,"DecisionCurve") for m in ["Threshold accuracy","Threshold precision","Threshold recall","Threshold false positive rate"]],"Accuracy, precision, recall and false-positive rate")
col(threshold,4,650,395,610,269,"Calibration","bin",[("Calibration observed rate","Calibration"),("Calibration mean prediction","Calibration")],"Calibration | observed vs mean predicted probability")
fair=page("fairness","Subgroups & SHAP","09  |  SUBGROUP ERRORS & EXPLAINABILITY",
          "Fixed 0.50 threshold; overlapping subgroup dimensions are not additive. Small groups need caution.")
slicer(fair,1,"Subgroups","dimension",20,130,610,90,"Subgroup dimension (default: sex)")
text_box(fair,93,650,130,610,90,"Model explanations summarize absolute log-odds contributions. They are not causal importance estimates.",12,"#315568","#E8EEF0")
rank(fair,3,20,235,610,429,"Subgroups","group",[("Subgroup accuracy","Subgroups"),("Subgroup recall","Subgroups"),("Subgroup FPR","Subgroups")],"Holdout error metrics by subgroup")
rank(fair,4,650,235,610,215,"Explainability","block",[("Mean absolute SHAP log odds","Explainability")],"Mean absolute linear SHAP | feature blocks")
rank(fair,5,650,465,610,199,"Subgroups","group",[("Subgroup records","Subgroups")],"Subgroup denominators")
history=page("historical","Historical context","10  |  HISTORICAL CONTEXT & LIFEBOAT RECORDS",
             "Separate published R aggregates and British inquiry design capacities; not joined to passenger rows.")
col(history,3,20,130,610,250,"HistoricalContext","group",[("Historical group records","HistoricalContext")],"Published historical counts | includes crew")
col(history,4,20,395,610,269,"HistoricalContext","group",[("Historical group survival","HistoricalContext")],"Published historical survival rates")
rank(history,5,650,130,610,460,"BoatRecords","boat",[("Design capacity","BoatRecords"),("Records mentioning boat","BoatRecords")],"Design capacity vs passenger record mentions")
text_box(history,93,650,600,610,64,"Record mentions are not occupancy or confirmed lifeboat passenger counts. Multi-label records may appear more than once.",11,"#315568","#E8EEF0")
pages=[overview,dem,geo,econ,groups,quality,model,threshold,fair,history]
save(DEFINITION/"pages/pages.json",{"$schema":SCHEMA+"definition/pagesMetadata/1.1.0/schema.json",
     "pageOrder":pages,"activePageName":overview})
properties={t["name"]:{"Column":{c["name"] for c in t["columns"]},"Measure":{m["name"] for m in t.get("measures",[])}} for t in tables}
visuals=list(DEFINITION.rglob("visual.json"))
for path in visuals:
    obj=json.loads(path.read_text()); pos=obj["position"]
    assert pos["x"]>=0 and pos["y"]>=0 and pos["x"]+pos["width"]<=1280.01 and pos["y"]+pos["height"]<=720.01,path
    for role in obj["visual"].get("query",{}).get("queryState",{}).values():
        for projection in role["projections"]:
            kind,ref=next(iter(projection["field"].items()))
            assert ref["Property"] in properties[ref["Expression"]["SourceRef"]["Entity"]][kind],path
for package in json.loads(rp.read_text())["resourcePackages"]:
    for item in package["items"]:
        assert (REPORT/"StaticResources"/package["type"]/item["path"]).is_file()
assert len(list((DEFINITION/"pages").glob("*/page.json")))==10
assert len([p for p in visuals if json.loads(p.read_text())["visual"]["visualType"]=="shapeMap"])==2
audit={"pages":len(pages),"visual_containers":len(visuals),"analytical_visuals":sum(json.loads(p.read_text())["visual"]["visualType"]!="textbox" for p in visuals),"measures":len(measure_names),"tables":len(tables),"relationships":len(rels),"passengers":len(passengers),"survivors":500,"shape_maps":2,"map_keys":3,"scope":"Structure, sources, field bindings and resource validation; Windows rendering and DAX execution pending."}
save(OUT/"build_audit.json",audit)
print(json.dumps(audit,indent=2))
