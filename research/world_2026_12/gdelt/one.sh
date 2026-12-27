#!/bin/bash
# 用法：one.sh 檔名.zip　下載→彙整→刪掉
f=$1; b=${f%%.*}; o=out/$b.csv; [ -s $o ] && exit 0
lab=$b; [ ${#b} -lt 8 ] && lab=M
for k in 1 2 3; do curl -sf -m 600 "https://storage.googleapis.com/data.gdeltproject.org/events/$f" -o tmp_$b.zip && break; sleep 3; done
[ -s tmp_$b.zip ] || { echo "FAIL $f"; exit 0; }
unzip -p tmp_$b.zip 2>/dev/null | ./agg $lab > $o.part && mv $o.part $o; rm -f tmp_$b.zip
