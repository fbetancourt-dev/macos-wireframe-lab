#import <Cocoa/Cocoa.h>

@interface AdvancedObjCController : NSWindowController
@end

int main(int argc, char **argv) {
    [NSApplication sharedApplication];
    AdvancedObjCController *wc = [[AdvancedObjCController alloc] init];
    if (argc > 1) {
        int ok = [wc.window savePNG:argv[1]];
        return ok ? 0 : 1;
    }
    [wc showWindow:nil];
    [[NSApplication sharedApplication] run];
    return 0;
}
