#!/usr/bin/env bash
# UmvfxCaster 빌드 (Maven 없이 javac). CP_DIR 에 서버의 paper-api / MythicMobs / libraries jar 를 모아 두고 실행.
# 예: CP_DIR=~/cpjars ./build.sh  → build/UmvfxCaster-<버전>.jar, server/plugins_custom/ 에 복사
set -e
cd "$(dirname "$0")"
CP_DIR=${CP_DIR:-$HOME/cpjars}
CP=$(ls "$CP_DIR"/*.jar | tr '\n' ':')
VER=$(grep '^version:' src/main/resources/plugin.yml | awk '{print $2}')
rm -rf build && mkdir -p build/classes
javac --release 21 -encoding UTF-8 -proc:none -cp "$CP" -d build/classes $(find src/main/java -name '*.java')
cp src/main/resources/* build/classes/
(cd build/classes && jar cf "../UmvfxCaster-$VER.jar" .)
cp "build/UmvfxCaster-$VER.jar" ../../server/plugins_custom/
echo "built build/UmvfxCaster-$VER.jar"
