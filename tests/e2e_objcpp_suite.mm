#import <Foundation/Foundation.h>
#include "MacOSShim.h"
#include "MacOSShimTest.h"
#include <string>
#include <vector>

@interface CPPBridgeHelper : NSObject
- (NSString *)formatItems:(const std::vector<std::string> &)items;
@end

@implementation CPPBridgeHelper
- (NSString *)formatItems:(const std::vector<std::string> &)items {
    std::string joined;
    for (size_t i = 0; i < items.size(); ++i) {
        if (i > 0) joined += ", ";
        joined += items[i];
    }
    return [NSString stringWithUTF8String:joined.c_str()];
}
@end

int main(int argc, char **argv) {
    @autoreleasepool {
        MacAppHandle app = mac_app_init(argc, argv);
        MacWindowHandle win = mac_window_create("ObjC++ E2E", 360, 220, 0);

        std::vector<std::string> layers = {"Top", "Bottom", "Dimension"};
        CPPBridgeHelper *helper = [[CPPBridgeHelper alloc] init];
        NSString *summary = [helper formatItems:layers];

        MacViewHandle lbl = mac_label_create([summary UTF8String], 0, 0);
        mac_window_set_content(win, lbl);
        mac_window_show(win);

        int found = mac_test_find_label(win, "Top, Bottom, Dimension");
        if (found != 1) {
            fprintf(stderr, "FAIL: ObjC++ std::vector -> NSString -> Qt label mismatch\n");
            return 1;
        }
        printf("[PASS] E2E ObjC++ (.mm) C++20 std::vector <-> Objective-C ARC <-> Qt6 verified\n");
        (void)app;
        return 0;
    }
}
