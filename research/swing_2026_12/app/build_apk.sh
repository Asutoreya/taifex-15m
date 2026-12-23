#!/bin/bash
# 編 APK。用法：LIB=工具資料夾 KEY=金鑰.p12 PASS=密碼 ./build_apk.sh [versionCode] [versionName]
# LIB 要有（都在 Google Maven／Maven Central，Apache 或 BSD 授權）：
#   aapt2（com.android.tools.build:aapt2 的 linux jar 解出來）、r8.jar（com.android.tools:r8）、apksig.jar（com.android.tools.build:apksig）、
#   android-all.jar（org.robolectric:android-all:15-robolectric-13954326，當 android.jar 用）
# 平常改頁面不用重編：跑 build_page.py、把 page/app.html 推上研究分支，App 下次打開就會換。外殼（Java、圖示）有改才要重編，
# versionCode 要加 1，MainActivity.VERSION 一起改，而且要用同一把金鑰，不然手機會拒絕更新。
set -euo pipefail; cd "$(dirname "$0")"; VC=${1:-1}; VN=${2:-1.0}; unset _JAVA_OPTIONS; B=build; rm -rf $B; mkdir -p $B/{cls,dex,assets}
grep -q "VERSION = $VC;" src/tw/asutoreya/swing/MainActivity.java || { echo "MainActivity.VERSION 和 versionCode $VC 不一樣"; exit 1; }
python3 build_page.py; cp ../page/app.html $B/assets/index.html
"$LIB/aapt2" compile --dir res -o $B/res.zip
"$LIB/aapt2" link -o $B/base.apk -I "$LIB/android-all.jar" --manifest AndroidManifest.xml -A $B/assets --min-sdk-version 26 --target-sdk-version 35 --version-code $VC --version-name $VN --java $B/gen $B/res.zip
javac -nowarn -encoding UTF-8 --release 8 -cp "$LIB/android-all.jar" -d $B/cls $(find src $B/gen -name '*.java') 2>&1 | grep -vE 'warning|Picked up|^Note' || true
java -cp "$LIB/r8.jar" com.android.tools.r8.D8 --release --min-api 26 --lib "$LIB/android-all.jar" --lib "$(dirname "$(dirname "$(readlink -f "$(command -v javac)")")")" --output $B/dex $(find $B/cls -name '*.class')
(cd $B/dex && zip -q -X ../base.apk classes.dex)
mkdir -p $B/t && javac -encoding UTF-8 -cp "$LIB/apksig.jar" -d $B/t tools/Sign.java
java -cp "$LIB/apksig.jar:$B/t" Sign $B/base.apk "$B/swing-$VN.apk" "$KEY" "$PASS"; ls -la "$B/swing-$VN.apk"
