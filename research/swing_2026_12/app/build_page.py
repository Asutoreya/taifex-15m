"""把 page/index.html（build.py 產生的）改成 App 版 page/app.html：插入 shim，改掉只適用 Claude 頁面的說明。先跑 page/build.py。"""
import os,re
H=os.path.dirname(os.path.abspath(__file__)); rd=lambda p:open(os.path.join(H,p),encoding='utf-8').read()
s=rd('../page/index.html')
def sub(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a); s=s.replace(a,b)
s=re.sub(r'<meta name="claude:search"[^>]*>\n?','',s)
URL='https://claude.ai/artifact/AfX9RR8YTM6on4ukpdgheq'
sub("box('y','還沒有檢查結果','每天 17:41 會自動查一次。')",f"box('y','App 看不到突發消息檢查','要不要減倍數，請看 <a href=\"{URL}\">Claude 裡的頁面</a>。')")
sub('更新中，約 2 分鐘','更新中…')
sub('寫好的話題不花額度，其他會用你的 Claude 額度回答。','App 裡只能聊寫好的話題。')
sub('這頁在台北 06:13、17:13、18:13、20:13、21:13 自動更新；打開頁面時資料舊了也會自動更新一次。','App 每次打開都會抓最新的，開著時每 15 分鐘抓一次。')
sub('頁面約 17:13 更新（晚了會在 18:13、20:13、21:13 再試）','約 17:00 算好（晚了會重試到 21:00）')
sub('頁面約 06:13 更新。只用收盤價','約 05:45 算好。只用收盤價')
sub('只有你自己看得到這裡填的資料。','這裡填的資料只存在這支手機裡。')
sub('</style></head>',rd('shim.css')+'</style>\n<script>\n'+rd('shim.js')+'</script></head>')
s=s.rstrip()+'\n<!--app-page:1-->\n'
open(os.path.join(H,'../page/app.html'),'w',encoding='utf-8').write(s); print('app.html',len(s))
