# libmfilm.so: M-Film's film OS (the film shelf, Home, its pages; no in-camera darkroom, as
# build_fork.sh --no-darkroom) and its viewfinder HUD with the X-Pan mask, with a port for the
# Sony camera's Android 2.3 (fos_android.c), for its ARM (armeabi). M-Film's sources are used as
# they are, from the mfilm folder at the top of this repository.
LOCAL_PATH := $(call my-dir)
MFILM := $(abspath $(LOCAL_PATH)/../../mfilm/ml-dev/filmos)

include $(CLEAR_VARS)
LOCAL_MODULE := mfilm
LOCAL_SRC_FILES := mfilm_jni.c fos_android.c \
    $(MFILM)/fos_hud.c $(MFILM)/fos_gfx.c $(MFILM)/fos_film.c \
    $(MFILM)/fos_ui.c $(MFILM)/fos_shelf.c $(MFILM)/fos_pages.c $(MFILM)/fos_print.c $(MFILM)/fos_nodark.c
LOCAL_C_INCLUDES := $(MFILM) $(LOCAL_PATH)
LOCAL_CFLAGS := -std=gnu99 -O2 -Wall -Wno-unused-parameter -DMFILM_VERSION=\"0.2.4-sony\"
LOCAL_LDLIBS := -lm
include $(BUILD_SHARED_LIBRARY)
