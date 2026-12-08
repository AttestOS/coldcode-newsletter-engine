"""Generate public REVIEW-ONLY newsletter drafts from public, approved source excerpts."""
import argparse,html,json,os,shutil
from datetime import date
from pathlib import Path
from .editorial import CONFIG, CloudflareAI, generate, render, render_blocked, attribution

def build(out,day,ai):
    root=Path(out)/'newsletter'
    if root.exists():shutil.rmtree(root)
    root.mkdir(parents=True)
    results={}
    for vid,cfg in CONFIG.items():
        result=generate(ai,vid); results[vid]={k:v for k,v in result.items() if k not in ('image','article')}
        dest=root/vid;dest.mkdir()
        if result['state']=='review':
            (dest/'hero.jpg').write_bytes(result['image']);(dest/'email.html').write_text(render(vid,result,day),encoding='utf8')
            article=result['article']
            lines=['# '+article['subject'],'',article['dek'],'']
            for section in article['sections']:lines+=['## '+section['title'],'',section['body'],'']
            lines+=['## Takeaway','',article['takeaway'],'','Source: '+cfg['source'],'',attribution(cfg),'','Source passage and any third-party material require rights review. DRAFT — human review required; not approved for sending.']
            (dest/'issue.md').write_text('\n'.join(lines),encoding='utf8')
        else:(dest/'email.html').write_text(render_blocked(vid,result['reason'],day),encoding='utf8')
        print(vid,':',result['state'],result.get('reason',''))
    cards=''.join(f'<a href="{html.escape(vid)}/email.html" style="display:block;background:white;padding:25px;color:#202622;text-decoration:none;border:1px solid #ddd9ce"><span style="font:700 11px Arial;letter-spacing:.14em;color:#716a5d">{ "READY FOR EDITORIAL REVIEW" if results[vid]["state"]=="review" else "WITHHELD — SOURCE OR QUALITY CHECK"}</span><h2 style="font:700 24px Georgia;margin:12px 0">{html.escape(cfg["title"])}</h2><span style="font:13px Arial;color:#515e57">Open draft →</span></a>' for vid,cfg in CONFIG.items())
    (root/'index.html').write_text(f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>ColdCode · Editorial Desk</title></head><body style="margin:0;background:#f3f1eb;color:#202622"><header style="background:#27312d;color:#f5f2e8;padding:34px 7% 58px"><p style="font:700 11px Arial;letter-spacing:.17em">COLDCODE / EDITORIAL DESK</p><h1 style="font:700 48px/1.05 Georgia;letter-spacing:-.03em;margin:44px 0 16px">Ideas worth<br>opening.</h1><p style="font:16px/1.65 Arial;max-width:560px;color:#d5dfd5">Venture-specific briefings, grounded in public sources and shaped for a human editor. Drafts only — never automatically sent.</p><p style="font:12px Arial;color:#cad0c7">{html.escape(day)} · SOURCE + AI QUALITY CHECKS · EDITORIAL APPROVAL REQUIRED</p></header><main style="max-width:1060px;margin:-24px auto 0;padding:0 24px 48px"><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px">{cards}</div><p style="font:14px/1.7 Arial;color:#555;margin-top:32px">Open Practice and KiLN remain on hold. Sources and applicability require editor review. No recipient data appears here.</p></main></body></html>''',encoding='utf8')
    (Path(out)/'editorial-status.json').write_text(json.dumps(results,indent=2),encoding='utf8')
    return results

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',default='dist');p.add_argument('--date',default=date.today().isoformat());p.add_argument('--max-ai-calls',type=int,default=24);args=p.parse_args()
    date.fromisoformat(args.date)
    ai=CloudflareAI(os.environ.get('NEWSLETTER_AI_ACCOUNT_ID',''),os.environ.get('NEWSLETTER_AI_TOKEN',''),max_calls=min(max(args.max_ai_calls,0),24))
    build(args.out,args.date,ai)
if __name__=='__main__':main()
