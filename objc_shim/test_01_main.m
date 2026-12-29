#import <Cocoa/Cocoa.h>

@interface BasicWindowController : NSWindowController
@end

int main(int argc, char **argv) {
    [NSApplication sharedApplication];
    BasicWindowController *wc = [[BasicWindowController alloc] init];
    if (argc > 1) {
        int ok = [wc.window savePNG:argv[1]];
        return ok ? 0 : 1;
    }
    [wc showWindow:nil];
    [[NSApplication sharedApplication] run];
    return 0;
}
