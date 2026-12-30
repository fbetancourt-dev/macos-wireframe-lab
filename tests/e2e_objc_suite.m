#import <Foundation/Foundation.h>
#import <objc/runtime.h>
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

@interface DynamicModel : NSObject
@property (nonatomic, copy) NSString* title;
- (NSString*)greet;
- (NSString*)swizzledGreet;
@end

@implementation DynamicModel
- (NSString*)greet { return @"original"; }
- (NSString*)swizzledGreet { return @"swizzled"; }
@end

@interface KVOObserver : NSObject
@property (nonatomic, copy) NSString* observed;
@end

@implementation KVOObserver
- (void)observeValueForKeyPath:(NSString*)kp ofObject:(id)obj change:(NSDictionary*)chg context:(void*)ctx {
    (void)obj; (void)ctx;
    if ([kp isEqualToString:@"title"]) {
        self.observed = chg[NSKeyValueChangeNewKey];
    }
}
@end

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

        // Dynamic runtime: NSClassFromString, performSelector:, KVC, KVO, Swizzling
        Class cls = NSClassFromString(@"DynamicModel");
        assert(cls != Nil);
        id dyn = [[cls alloc] init];
        KVOObserver* obs = [KVOObserver new];
        [dyn addObserver:obs forKeyPath:@"title" options:NSKeyValueObservingOptionNew context:NULL];
        [dyn setValue:@"GoldenGate" forKey:@"title"];
        assert([[dyn valueForKey:@"title"] isEqualToString:@"GoldenGate"]);
        assert([obs.observed isEqualToString:@"GoldenGate"]);
        [dyn removeObserver:obs forKeyPath:@"title"];
        assert([[dyn performSelector:@selector(greet)] isEqualToString:@"original"]);
        Method m1 = class_getInstanceMethod(cls, @selector(greet));
        Method m2 = class_getInstanceMethod(cls, @selector(swizzledGreet));
        method_exchangeImplementations(m1, m2);
        assert([[dyn performSelector:@selector(greet)] isEqualToString:@"swizzled"]);
        printf("[PASS] E2E ObjC Dynamic Runtime (NSClassFromString, performSelector, KVC/KVO, Swizzling) verified\n");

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
