#import <Foundation/Foundation.h>
#include "MacOSShim.h"
#include "MacOSShimTest.h"

static MacAppHandle g_app = NULL;
static MacWindowHandle g_win = NULL;
static MacViewHandle g_lbl = NULL;
static int g_btnClicks = 0;

static void _gsTick(void* ud) {
    (void)ud;
    @autoreleasepool {
        [[NSRunLoop mainRunLoop] runMode:NSDefaultRunLoopMode beforeDate:nil];
    }
}

static void _onObjCBtn(void* ud) {
    (void)ud;
    g_btnClicks++;
    NSString* txt = [NSString stringWithFormat:@"ObjC Clicks: %d", g_btnClicks];
    mac_label_set_text(g_lbl, [txt UTF8String]);
}

@interface E2EDriver : NSObject
- (void)runChecks:(NSTimer*)t;
@end

@implementation E2EDriver
- (void)runChecks:(NSTimer*)t {
    [t invalidate];
    assert(mac_test_click_button(g_win, "ObjC Action") == 1);
    mac_test_wait_ms(20);
    assert(mac_test_find_label(g_win, "ObjC Clicks: 1") == 1);
    printf("[PASS] E2E ObjC QTest::mouseClick + GNUstep NSTimer/NSRunLoop verified\n");
    mac_app_quit(g_app);
}
@end

int main(int argc, char** argv) {
    @autoreleasepool {
        NSString* brdPath = (argc > 1) ? [NSString stringWithUTF8String:argv[1]]
                                       : @"tests/fixtures/LED_resistor.brd";
        NSData* data = [NSData dataWithContentsOfFile:brdPath];
        NSError* err = nil;
        NSXMLDocument* xml = [[NSXMLDocument alloc] initWithData:data options:0 error:&err];
        assert(xml != nil);
        NSArray* els = [xml nodesForXPath:@"//board/elements/element" error:&err];
        assert([els count] == 2);
        printf("[PASS] E2E ObjC GNUstep NSXMLDocument parsed 2 board elements\n");

        g_app = mac_app_init(argc, argv);
        g_win = mac_window_create("E2E ObjC Suite", 480, 300, 0);
        MacViewHandle stack = mac_stack_create(1, 8);
        g_lbl = mac_label_create("ObjC Clicks: 0", 1, 0);
        MacViewHandle btn = mac_button_create("ObjC Action", 1, _onObjCBtn, NULL);
        mac_stack_add_view(stack, g_lbl, 0, 1);
        mac_stack_add_view(stack, btn, 0, 1);
        mac_window_set_content(g_win, stack);
        mac_app_set_idle_tick(g_app, _gsTick, NULL);

        E2EDriver* drv = [E2EDriver new];
        [NSTimer scheduledTimerWithTimeInterval:0.05 target:drv selector:@selector(runChecks:) userInfo:nil repeats:NO];

        mac_window_show(g_win);
        return mac_app_run(g_app);
    }
}
