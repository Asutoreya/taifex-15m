import sys, pickle, shutil, os
sys.path.insert(0,'.')
import fetch
tds,files=pickle.load(open('tests/fx.pkl','rb'))
fetch.DATA='tests/out'; fetch.BARS=fetch.DATA+'/bars'
shutil.rmtree(fetch.DATA,ignore_errors=True)
fetch.list_files=lambda: [(td,f"Daily_{td:%Y_%m_%d}.zip") for td in tds]
fetch.get=lambda url: files[url.split('/')[-1]]
fetch.main()
