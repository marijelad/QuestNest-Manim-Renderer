"""Deterministic, English publishing copy derived from Python AST; never executes scripts."""
from __future__ import annotations
import ast, csv, html, json, re, tokenize
from pathlib import Path

STOP={"and","the","for","with","from","into","how","using","your","this","that","lesson","maths","math","mathematics","grade","year","what","when","where","why","more","than","are","one","two","three","step","steps","of","in","to","as","by","on","a","an","is","it","be"}
TOPICS=[
 (r"power|exponent|indices|index law",["powers and exponents","index laws"],["Exponents","Powers"]),
 (r"coordinate|quadrant|graph",["coordinates and graphs","coordinate geometry"],["Coordinates","Graphs"]),
 (r"fraction|decimal|percentage",["number skills","fractions decimals percentages"],["NumberSkills"]),
 (r"equation|algebra|factoris|factoriz|expression",["algebra practice"],["Algebra"]),
 (r"geometry|triangle|angle|circle|pythag|trigon",["geometry practice"],["Geometry"]),
 (r"probability|statistics|mean|median|scatter|data",["probability and statistics"],["Statistics"]),
 (r"ratio|proportion|scale",["ratio and proportion"],["Ratio"]),
]
def clean(value, limit=300):
    if not isinstance(value,str): return ""
    return re.sub(r"\s+"," ",value).strip()[:limit]
def words(value):
    return [w for w in re.findall(r"[A-Za-z][A-Za-z0-9'-]*",value.lower()) if w not in STOP and len(w)>2]
def uniq(values,limit=None):
    out=[];seen=set()
    for v in values:
        v=clean(v,120)
        if not v or v.casefold() in seen: continue
        seen.add(v.casefold());out.append(v)
        if limit and len(out)>=limit: break
    return out
def human(value):
    value=re.sub(r"(?<=[a-z0-9])(?=[A-Z])"," ",value)
    return clean(re.sub(r"[_-]+"," ",value),100)
def literal_lesson(tree):
    for node in tree.body:
        if isinstance(node,ast.Assign):
            if not any(isinstance(t,ast.Name) and t.id=="LESSON" for t in node.targets): continue
            value=node.value
        elif isinstance(node,ast.AnnAssign) and isinstance(node.target,ast.Name) and node.target.id=="LESSON":
            value=node.value
        else: continue
        try:
            result=ast.literal_eval(value)
            if isinstance(result,dict):return result
        except (ValueError,TypeError,SyntaxError,MemoryError,RecursionError):pass
    return {}
def text_calls(tree,scene):
    class_node=next((x for x in tree.body if isinstance(x,ast.ClassDef) and x.name==scene),None)
    main=class_node or tree
    evidence=[]
    doc=ast.get_docstring(main) if isinstance(main,(ast.ClassDef,ast.Module)) else None
    if doc:evidence.append(clean(doc))
    for node in ast.walk(main):
        if not isinstance(node,ast.Call) or not node.args:continue
        callee=node.func.id if isinstance(node.func,ast.Name) else node.func.attr if isinstance(node.func,ast.Attribute) else ""
        if callee in {"Text","MarkupText","Tex","MathTex"} and isinstance(node.args[0],ast.Constant) and isinstance(node.args[0].value,str):
            value=clean(node.args[0].value,140)
            if value and len(re.findall("[A-Za-z]{2,}",value))>=2 and "\\" not in value:evidence.append(value)
    return uniq(evidence,6)
def describe(path:Path,scene:str):
    if path.stat().st_size>4*1024**2: raise ValueError("Source too large for static description parser")
    with tokenize.open(path) as f: tree=ast.parse(f.read(),filename=str(path))
    lesson=literal_lesson(tree)
    evidence=text_calls(tree,scene)
    name=clean(lesson.get("title"),100)
    grade=lesson.get("grade")
    grade=grade if isinstance(grade,int) and 1<=grade<=13 else None
    if not grade:
        m=re.fullmatch(r"Grade(\d+)Lesson",scene)
        grade=int(m.group(1)) if m and 1<=int(m.group(1))<=13 else None
    if not name and evidence:
        # Use first meaningful visible text or class docstring; avoid generic titles.
        name=next((x for x in evidence if x.casefold() not in {"questnest","maths","mathematics","welcome"} and len(x)<=85),"")
    if not name: name=human(path.parent.name if path.stem=="lesson" else path.stem) or human(scene)
    name=re.sub(r"^\d+\s+","",name).strip() or human(scene) or "Mathematics lesson"
    unit=re.sub(r"^\d+\s+","",clean(lesson.get("unit"),100))
    learning=lesson.get("learning") if isinstance(lesson.get("learning"),dict) else {}
    demo=lesson.get("demonstration") if isinstance(lesson.get("demonstration"),dict) else {}
    concept=clean(learning.get("concept"),380)
    hook=clean(learning.get("hook"),180)
    correction=clean(learning.get("correction"),220)
    demo_q=clean(demo.get("question"),180)
    examples=lesson.get("examples") if isinstance(lesson.get("examples"),list) else []
    checks=[clean(learning.get("q1"),160),clean(learning.get("q2"),160)]
    # Separate unbranded series; original course descriptions remain unchanged.
    neutral=lesson.get("series")=="Real-Life Mathematics" and grade in range(6,13)
    if neutral:
        tier=clean(lesson.get("tier"),70)
        lesson_id=clean(lesson.get("lesson_id"),20)
        if not re.fullmatch(r"Y(?:06|07|08|09|10|11|12)-[0-9]{3}",lesson_id):lesson_id=""
        title=(name+" | Year "+str(grade)+" Real-Life Maths")[:100].rstrip()
        lead=f"Learn {name} through practical, everyday mathematics. Year {grade} — {tier}."
        desc=[lead]
        if concept:desc.append(concept)
        if demo_q:desc.append("Worked real-life problem: "+demo_q)
        if checks[0]:desc.append("Try it yourself: "+checks[0])
        if lesson.get("notebook_style")=="notebook-v7" and len(examples)==12:
            desc.append("Practise twelve examples with guided worked solutions, prediction, independent practice and a final challenge in the illustrated notebook format.")
        desc.append("Follow the worked reasoning, pause to practise, and compare your answer.")
        tier_tags=["GCSEMaths"] if tier.startswith("GCSE") and "Extension" not in tier else (["PostGCSE","ALevelMaths"] if grade==12 else ["MathsPreparation"])
        h=["RealLifeMaths","MathsEducation","Year"+str(grade)+"Maths"]+tier_tags
        tags=[name,unit,"real life maths","mathematics","maths practice",f"year {grade} maths",tier]
        for pattern,terms,hashtags_ in TOPICS:
            if re.search(pattern,name+" "+unit,re.I):tags+=terms;h+=hashtags_
        tags=uniq(tags+words(name),22)
        while len(", ".join(tags))>470:tags.pop()
        hashtags=" ".join("#"+re.sub(r"[^A-Za-z0-9]","",x) for x in uniq(h,8))
        caption=((hook+" ") if hook else "")+(concept or "Practise "+name+".")+" "+hashtags
        return {"title":title,"lesson_title":name,"grade":grade,"unit":unit,"tier":tier,"series":"Real-Life Mathematics","lesson_id":lesson_id,"route_key":f"Y{grade:02}","description":"\n\n".join(desc)+"\n\n"+hashtags,"caption":caption[:750],"hashtags":hashtags,"tags":", ".join(tags),"source_method":"LESSON literal","needs_review":False,"language":"en"}
    title=name+(" | Year "+str(grade)+" Maths" if grade else " | Maths")+" | QuestNest"
    title=title[:100].rstrip()
    lead=(f"This Year {grade} maths lesson from QuestNest explores {name}." if grade else f"Explore {name} in this QuestNest maths lesson.")
    desc=[lead]
    if concept: desc.append(concept)
    elif not lesson and evidence:
        desc.append("The animation illustrates: "+ "; ".join(evidence[:3])+".")
    if hook and hook.casefold()!=concept.casefold(): desc.append(hook)
    bullet=[]
    if demo_q:bullet.append("Work through a demonstration: "+demo_q)
    if correction:bullet.append("Identify and correct a common misconception related to the topic.")
    if examples:bullet.append(f"Practise with {len(examples)} worked and practice examples.")
    if any(checks):bullet.append("Check your understanding with questions from the lesson.")
    if bullet:desc.append("In this lesson:\n"+"\n".join("• "+x for x in bullet))
    desc.append("Follow QuestNest for more mathematics lessons and practice.")
    h=["QuestNest","Maths","MathEducation"]
    if grade:h.append("Year"+str(grade)+"Maths")
    tags=[name,unit,"QuestNest","maths lesson","mathematics","math tutorial"]
    if grade:tags.extend([f"year {grade} maths",f"year {grade} math",f"year {grade} mathematics"])
    for pattern,terms,hashtags in TOPICS:
        if re.search(pattern,name+" "+unit,re.I): tags+=terms;h+=hashtags
    tags+=words(name)
    tags=uniq(tags,22)
    while len(", ".join(tags))>470: tags.pop()
    hashtags=" ".join("#"+re.sub(r"[^A-Za-z0-9]","",x) for x in uniq(h,8) if re.sub(r"[^A-Za-z0-9]","",x))
    caption=(hook+" " if hook else "")+(concept if concept else f"Learn {name} with QuestNest.")+" "+hashtags
    return {"title":title,"lesson_title":name,"grade":grade,"unit":unit,"description":"\n\n".join(desc)+"\n\n"+hashtags,
            "caption":caption[:750],"hashtags":hashtags,"tags":", ".join(tags),
            "source_method":"LESSON literal" if lesson else ("static scene text" if evidence else "filename/class fallback"),
            "needs_review":not bool(lesson),"language":"en"}
def social_rows(rows):
    result=[]
    for row in rows:
        if not isinstance(row.get("social"),dict):continue
        # Copy only known fields; keep untrusted artifact text as text.
        data={k:row["social"].get(k) for k in ("title","lesson_title","grade","unit","tier","series","lesson_id","route_key","description","caption","hashtags","tags","source_method","needs_review","language")}
        for k,v in list(data.items()):
            if isinstance(v,str):data[k]=v[:6000]
            elif not isinstance(v,(bool,int,type(None))):data[k]=None
        data.update(source=str(row.get("source",""))[:800],scene=str(row.get("scene",""))[:100],
                    status=str(row.get("status",""))[:40],file=str(row.get("file",""))[:300],
                    narration=str(row.get("narration",""))[:40],lesson_number=row.get("lesson_number") if isinstance(row.get("lesson_number"),int) else None)
        data["preview"]=data["narration"] in {"quick","silent"}
        try:data["orientation"]="mobile" if int(row.get("height",0))>int(row.get("width",0)) else "landscape"
        except (ValueError,TypeError):data["orientation"]=""
        result.append(data)
    return result
def write_social(output,rows):
    records=social_rows(rows)
    (output/"social_metadata.json").write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding="utf-8")
    columns=["title","description","caption","hashtags","tags","grade","unit","tier","series","lesson_id","route_key","orientation","source","scene","status","file","narration","source_method","needs_review"]
    with (output/"social_metadata.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=columns,extrasaction="ignore");w.writeheader();w.writerows([{k:(chr(39)+v if isinstance(v,str) and v.startswith(("=","+","-","@")) else v) for k,v in r.items()} for r in records])
    cards=[]
    for rec in records:
        fields=[]
        for key,label in [("title","YouTube title"),("description","YouTube description"),("caption","Social caption"),("hashtags","Hashtags"),("tags","YouTube tags")]:
            fields.append(f'<label>{label}<textarea readonly rows="{5 if key=="description" else 2}">{html.escape(str(rec.get(key) or ""))}</textarea></label><button type="button">Copy</button>')
        warning=" • PREVIEW / silent" if rec["preview"] else ""
        cards.append("<article><h2>"+html.escape(str(rec["title"]))+"</h2><p>"+html.escape(rec["status"]+warning)+"</p>"+"".join(fields)+"</article>")
    (output/"social_metadata.html").write_text("""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Lesson publishing copy</title><style>body{font:15px system-ui;background:#101c2b;color:#e7edf7;max-width:1000px;margin:auto;padding:24px}article{background:#192b40;padding:18px;margin:16px 0;border-radius:12px}textarea{display:block;width:100%;box-sizing:border-box;background:#101c2b;color:white;padding:8px;border:1px solid #61758c;border-radius:6px}button{padding:6px 10px;margin:7px 0 15px;background:#71edcc;border:0;border-radius:5px}label{display:block;font-weight:650}p{color:#a3b3c8}</style><h1>Lesson publishing copy</h1><p>Generated from the full source script. Review before publishing, especially for previews and fallback titles.</p><div id="status" role="status"></div>"""+ "".join(cards)+"""<script>document.addEventListener('click',async e=>{if(e.target.tagName!=='BUTTON')return;const t=e.target.previousElementSibling.querySelector('textarea');try{await navigator.clipboard.writeText(t.value);e.target.textContent='Copied'}catch{t.focus();t.select();e.target.textContent='Selected — Ctrl+C'}})</script></html>""",encoding="utf-8")
    return records
