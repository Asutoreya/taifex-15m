import zipfile,io,sys
p='/home/user/thstarshine/taifex-crawler/data/Daily_2022_11_08.zip'
z=zipfile.ZipFile(p)
for i in z.infolist(): print(i.filename,i.file_size)
b=z.read(z.infolist()[0]); L=b[:1500].decode('big5','replace').split('\n')
for x in L[:8]: print(repr(x))
