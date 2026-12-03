# Build environment for apps on Sony's PlayMemories Camera Apps platform (A6500: Android 2.3.7,
# API 10). No Gradle: the old Android Gradle plugins lived on jcenter, which is gone. The tools are
# used directly (aapt, javac, dx, apksigner), as build/sony/build-apk.sh does.
#   docker build -t sony-app-build:1 build/sony
FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends \
        openjdk-8-jdk-headless ca-certificates curl unzip zip git make python3 file \
    && rm -rf /var/lib/apt/lists/*
ENV JAVA_HOME=/usr/lib/jvm/java-8-openjdk-amd64

# Android 2.3.3 (API 10) and build-tools 25.0.3 (aapt, dx, zipalign, apksigner)
ARG REPO=https://dl.google.com/android/repository
RUN mkdir -p /opt/android/platforms /opt/android/build-tools \
    && curl -sSL -o /tmp/p.zip $REPO/android-2.3.3_r02.zip && unzip -q /tmp/p.zip -d /tmp/p \
    && mv /tmp/p/* /opt/android/platforms/android-10 && rm -rf /tmp/p /tmp/p.zip \
    && curl -sSL -o /tmp/b.zip $REPO/build-tools_r25.0.3-linux.zip && unzip -q /tmp/b.zip -d /tmp/b \
    && mv /tmp/b/* /opt/android/build-tools/25.0.3 && rm -rf /tmp/b /tmp/b.zip
ENV ANDROID_JAR=/opt/android/platforms/android-10/android.jar \
    BUILD_TOOLS=/opt/android/build-tools/25.0.3

# NDK r12b: still builds for Android 2.3 (android-9; r15 already moved its minimum to 14), with GCC
# 4.9 (r15c's clang needs libncurses5, which Ubuntu 24.04 no longer has)
RUN curl -sSL -o /tmp/ndk.zip $REPO/android-ndk-r12b-linux-x86_64.zip \
    && unzip -q /tmp/ndk.zip -d /opt && rm /tmp/ndk.zip
ENV NDK=/opt/android-ndk-r12b

# Jasmin 2.4, to assemble the Sony API stubs of OpenMemories-Framework (as its stubs/build.gradle does)
RUN curl -sSL -o /tmp/j.zip "https://sourceforge.net/projects/jasmin/files/jasmin/jasmin-2.4/jasmin-2.4.zip/download" \
    && unzip -q /tmp/j.zip -d /tmp/j && mkdir -p /opt/jasmin && find /tmp/j -name jasmin.jar -exec cp {} /opt/jasmin/ \; \
    && rm -rf /tmp/j /tmp/j.zip && test -f /opt/jasmin/jasmin.jar

# Android 4.4 (API 19), only to compile OpenMemories-Framework's wrappers: they read a few constants
# that came after 2.3 (ExifInterface.TAG_ISO, ...), which javac copies into the classes. Apps are
# compiled against API 10, so they can't call anything the camera lacks.
RUN curl -sSL -o /tmp/p19.zip $REPO/android-19_r04.zip && unzip -q /tmp/p19.zip -d /tmp/p19 \
    && mv /tmp/p19/* /opt/android/platforms/android-19 && rm -rf /tmp/p19 /tmp/p19.zip

# OpenMemories-Framework (Sony API stubs + wrappers): stubs.jar (compile only, the camera has the real
# classes) and framework.jar (bundled into the app)
RUN git clone -q --depth 1 https://github.com/ma1co/OpenMemories-Framework.git /opt/omf \
    && mkdir -p /opt/omf/out/stubs /opt/omf/out/framework \
    && cd /opt/omf/stubs/src/main/jasmin \
    && find . -name '*.j' | sed 's|^\./||' > /tmp/jfiles \
    && java -jar /opt/jasmin/jasmin.jar -d /opt/omf/out/stubs $(cat /tmp/jfiles) > /tmp/jasmin.log || (tail -30 /tmp/jasmin.log; exit 1) \
    && cd /opt/omf/out/stubs && jar cf /opt/omf/stubs.jar . \
    && find /opt/omf/framework/src/main/java -name '*.java' > /tmp/ffiles \
    && javac -nowarn -source 1.6 -target 1.6 -bootclasspath /opt/android/platforms/android-19/android.jar -cp /opt/omf/stubs.jar \
             -d /opt/omf/out/framework @/tmp/ffiles 2> /tmp/javac.log || (tail -40 /tmp/javac.log; exit 1) \
    && cd /opt/omf/out/framework && jar cf /opt/omf/framework.jar . \
    && ls -la /opt/omf/*.jar

WORKDIR /work
