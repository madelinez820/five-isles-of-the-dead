import sys,json,urllib.request,urllib.parse,re,time
def api(**k):
    k.update(format="json");r=urllib.request.Request("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(k),headers={"User-Agent":"audio-research-script/1.0"});return json.load(urllib.request.urlopen(r,timeout=30))
seen=set()
for q in sys.argv[1:]:
    print("##",q)
    d=api(action="query",generator="search",gsrsearch=q+" filetype:audio",gsrnamespace=6,gsrlimit=25,prop="imageinfo",iiprop="url|size|extmetadata|mime")
    for p in sorted(d.get("query",{}).get("pages",{}).values(),key=lambda p:p["index"]):
        i=p["imageinfo"][0];m=i["extmetadata"];g=lambda k:re.sub("<[^>]+>","",m.get(k,{}).get("value",""))[:110].replace("\n"," ")
        if p["title"] in seen: continue
        seen.add(p["title"]);print(p["title"][5:],"|",g("LicenseShortName"),"| %.0fs"%i.get("duration",0),"|",i["size"]>>10,"KB |",g("ImageDescription"))
    time.sleep(15)
