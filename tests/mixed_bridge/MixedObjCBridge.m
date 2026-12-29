#import <Foundation/Foundation.h>
#include "MixedObjCBridge.h"

extern void swift_on_objc_ping(const char* msg);

int objc_parse_eagle_and_notify(const char* brd_path, SwiftBoardCallback cb) {
    @autoreleasepool {
        if (!brd_path) return -1;
        NSString* path = [NSString stringWithUTF8String:brd_path];
        NSData* data = [NSData dataWithContentsOfFile:path];
        if (!data) return -2;
        NSError* err = nil;
        NSXMLDocument* xml = [[NSXMLDocument alloc] initWithData:data options:0 error:&err];
        if (!xml) return -3;
        NSArray* elements = [xml nodesForXPath:@"//board/elements/element" error:&err];
        int count = (int)[elements count];
        NSString* summary = [NSString stringWithFormat:@"ObjC+GNUstep parsed %d elements from %@",
                             count, [path lastPathComponent]];
        if (cb) {
            cb([summary UTF8String], count);
        }
        swift_on_objc_ping("ObjC->Swift @_cdecl OK");
        return count;
    }
}
