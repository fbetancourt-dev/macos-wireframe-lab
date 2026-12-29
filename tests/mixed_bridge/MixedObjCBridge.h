#ifndef MIXED_OBJC_BRIDGE_H
#define MIXED_OBJC_BRIDGE_H

#ifdef __cplusplus
extern "C" {
#endif

typedef void (*SwiftBoardCallback)(const char* summary, int element_count);
int objc_parse_eagle_and_notify(const char* brd_path, SwiftBoardCallback cb);

#ifdef __cplusplus
}
#endif

#endif
