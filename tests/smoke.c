#include <jni.h>
JNIEXPORT jint JNICALL Java_Smoke_nativeAnswer(JNIEnv *env, jclass cls) {
    (void)env; (void)cls;
    return 42;
}
