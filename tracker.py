"""Public Microsoft Display Catalog, market IT. Never treat subscription entitlements as purchase prices."""
import argparse, datetime as dt, json, pathlib, time, urllib.request, re
from decimal import Decimal
from zoneinfo import ZoneInfo
ROOT=pathlib.Path(__file__).parent
API="https://displaycatalog.mp.microsoft.com/v7.0/products"
UTC=dt.timezone.utc

def read(path,default):
    return json.loads(path.read_text()) if path.exists() else default

def cents(n):
    if isinstance(n,bool) or n is None: return None
    try: return int((Decimal(str(n))*100).quantize(Decimal("1")))
    except Exception: return None

def active(c,now):
    day=now.isoformat()
    def parse(v):
        return dt.datetime.fromisoformat(re.sub(r"(\.\d{6})\d+",r"\1",v.replace("Z","+00:00")))
    try:
        return (not c.get("StartDate") or parse(c["StartDate"])<=now) and (not c.get("EndDate") or parse(c["EndDate"])>=now)
    except ValueError: return False

def price(product,now):
    public=[]; restricted=[]
    for item in product.get("DisplaySkuAvailabilities",[]):
        sku=item.get("Sku",{})
        if sku.get("Properties",{}).get("IsTrial") or sku.get("Properties",{}).get("IsDemo"): continue
        for a in item.get("Availabilities",[]):
            c=a.get("Conditions",{}); actions=set(a.get("Actions",[]))
            if not {"Purchase","Browse"}<=actions or not active(c,now): continue
            platforms=c.get("ClientConditions",{}).get("AllowedPlatforms",[])
            if not any(x.get("PlatformName")=="Windows.Xbox" for x in platforms): continue
            p=a.get("OrderManagementData",{}).get("Price",{})
            if p.get("CurrencyCode")!="EUR": continue
            sale,base=cents(p.get("ListPrice")),cents(p.get("MSRP"))
            if sale is None or base is None or base<0 or sale<0: continue
            candidate=(sale,base)
            # Redeem identifies normal retail availability here; other offers may be restricted.
            if "Redeem" in actions: public.append(candidate)
            else: restricted.append(candidate)
    if not public: return {"status":"unavailable","base":None,"sale":None,"conditional":None}
    sale,base=min(public)
    other=min((s for s,b in restricted if s>0 and s<sale),default=None)
    return {"status":"ok","base":base,"sale":sale,"conditional":other}

def cover(p):
    for purpose in ("BoxArt","Poster","BrandedKeyArt","Tile"):
        for i in p.get("LocalizedProperties",[{}])[0].get("Images",[]):
            u=i.get("Uri","")
            if i.get("ImagePurpose")==purpose and (u.startswith("//store-images.s-microsoft.com/") or u.startswith("https://store-images.s-microsoft.com/")):
                return ("https:"+u if u.startswith("//") else u).split("?")[0]+"?w=112&h=112"
    return None

def fetch(ids):
    results={}
    for i in range(0,len(ids),20):
        batch=ids[i:i+20]
        for attempt in range(3):
            try:
                url=API+"?bigIds="+",".join(batch)+"&market=IT&languages=it-it"
                req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Accept":"application/json"})
                with urllib.request.urlopen(req,timeout=30) as f: data=json.load(f)
                found={p["ProductId"]:p for p in data["Products"]}
                results.update(found)
                break
            except Exception:
                if attempt==2: raise
                time.sleep(2**attempt)
    return results

def update(wishlist,old,products,now):
    day=now.astimezone(ZoneInfo("Europe/Rome")).date().isoformat()
    prev={x["id"]:x for x in old.get("games",[])}
    games=[]
    for w in wishlist:
        id=w["id"]; before=prev.get(id,{})
        p=products.get(id)
        current=price(p,now) if p is not None else {"status":"missing","base":None,"sale":None,"conditional":None}
        # Only store actual observations. An absent product is not a zero or a delisting.
        record={"date":day,**current}
        history=[h for h in before.get("history",[]) if h["date"]!=day]+[record]
        history.sort(key=lambda h:h["date"])
        games.append({**w,"image":(cover(p) if p else None) or before.get("image"),"url":"https://www.xbox.com/it-IT/games/store/-/"+id,"current":current,"history":history})
    return {"market":"IT","currency":"EUR","checked_at":now.isoformat(),"games":games}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--snapshot",type=pathlib.Path,help="Initial source cache, never used by daily job")
    args=parser.parse_args()
    wishlist=read(ROOT/"wishlist.json",[])
    ids=[x["id"] for x in wishlist]
    if not ids or len(ids)!=len(set(ids)) or not all(re.fullmatch(r"[A-Z0-9]{12}",i) for i in ids): raise ValueError("Invalid/duplicate ProductId")
    out=ROOT/"site/prices.json"
    products=read(args.snapshot,{}) if args.snapshot else fetch(ids)
    if len(set(ids)&products.keys())<len(ids)*.8: raise RuntimeError("Incomplete catalog response; preserve prior history.")
    data=update(wishlist,read(out,{}),products,dt.datetime.now(UTC))
    temp=out.with_suffix(".tmp"); temp.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":"))+"\n");temp.replace(out)
    print(f"{len(data['games'])} monitored; {sum(g['current']['status']=='ok' for g in data['games'])} public prices")
if __name__=="__main__": main()
