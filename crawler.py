import argparse,time,urllib.request,urllib.robotparser,urllib.parse
from html.parser import HTMLParser
from collections import deque
from engine import connect,add
class Page(HTMLParser):
 def __init__(self):super().__init__();self.links=[];self.words=[];self.title=[];self.in_title=False;self.skip=0;self.noindex=False;self.nofollow=False
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag in ('script','style'):self.skip+=1
  if tag=='title':self.in_title=True
  if tag=='a' and a.get('href') and 'nofollow' not in a.get('rel','').lower():self.links.append(a['href'])
  if tag=='meta' and a.get('name','').lower() in ('robots','yogurbot'):
   v=a.get('content','').lower();self.noindex |= 'noindex' in v or 'none' in v;self.nofollow |= 'nofollow' in v or 'none' in v
 def handle_endtag(self,tag):
  if tag in ('script','style'):self.skip=max(0,self.skip-1)
  if tag=='title':self.in_title=False
 def handle_data(self,data):
  if not self.skip:
   self.words.append(data.strip())
   if self.in_title:self.title.append(data.strip())
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None
opener=urllib.request.build_opener(NoRedirect())
def fetch(url):return opener.open(urllib.request.Request(url,headers={'User-Agent':'YogurBot/0.2'}),timeout=12)
def crawl(seeds,limit):
 queue=deque(seeds);seen=set();robots={};last={};count=0;attempts=0
 allowed={urllib.parse.urlsplit(s).netloc for s in seeds}
 with connect() as c:
  while queue and count<limit and attempts<limit*5:
   url=urllib.parse.urldefrag(queue.popleft())[0];p=urllib.parse.urlsplit(url)
   if url in seen or p.scheme not in ('http','https') or p.netloc not in allowed or p.username or p.password:continue
   seen.add(url);attempts+=1;origin=p.scheme+'://'+p.netloc
   try:
    if origin not in robots:
     r=urllib.robotparser.RobotFileParser();r.set_url(origin+'/robots.txt')
     try:
      with fetch(r.url) as f:r.parse(f.read(512000).decode('utf8','replace').splitlines())
     except urllib.error.HTTPError as e:
      if e.code==404:r.parse([])
      else:r.disallow_all=True
     except Exception:r.disallow_all=True
     robots[origin]=r;last[origin]=time.monotonic()
    r=robots[origin]
    if not r.can_fetch('YogurBot',url):continue
    rate=r.request_rate('YogurBot');delay=max(2,r.crawl_delay('YogurBot') or 0,rate.seconds/rate.requests if rate and rate.requests else 0);time.sleep(max(0,delay-(time.monotonic()-last[origin])));last[origin]=time.monotonic()
    with fetch(url) as f:
     if f.headers.get_content_type()!='text/html':continue
     directives=' '.join(f.headers.get_all('X-Robots-Tag',[])).lower();raw=f.read(2000000).decode(f.headers.get_content_charset() or 'utf8','replace')
    page=Page();page.feed(raw)
    if not page.noindex and 'noindex' not in directives and 'none' not in directives:
     add(c,url,' '.join(page.title) or url,' '.join(page.words));count+=1;print(count,url,flush=True)
    if not page.nofollow and 'nofollow' not in directives and 'none' not in directives:
     queue.extend(urllib.parse.urljoin(url,l) for l in page.links[:500])
   except Exception as e:print('Skipped',url,type(e).__name__)
 return count
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('seeds',nargs='+');p.add_argument('--limit',type=int,default=100);a=p.parse_args();crawl(a.seeds,a.limit)
