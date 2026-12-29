#import <Cocoa/Cocoa.h>
#include <objc/runtime.h>

@implementation NSObject
+ (instancetype)alloc {
    return class_createInstance(self, 0);
}
+ (Class)class {
    return self;
}
- (instancetype)init {
    return self;
}
- (BOOL)isKindOfClass:(Class)cls {
    for (Class c = object_getClass(self); c != Nil; c = class_getSuperclass(c)) {
        if (c == cls) return YES;
    }
    return NO;
}
@end

@implementation NSString
+ (instancetype)stringWithUTF8String:(const char *)s {
    NSString *obj = [[self alloc] init];
    obj->_utf8 = s ? strdup(s) : "";
    return obj;
}
- (const char *)UTF8String {
    return _utf8 ? _utf8 : "";
}
@end

@implementation NSConstantString
- (const char *)UTF8String {
    return c_string ? c_string : "";
}
@end

@implementation NSFont
+ (instancetype)systemFontOfSize:(CGFloat)size {
    NSFont *f = [[NSFont alloc] init];
    f->_size = size;
    f->_bold = NO;
    return f;
}
+ (instancetype)boldSystemFontOfSize:(CGFloat)size {
    NSFont *f = [[NSFont alloc] init];
    f->_size = size;
    f->_bold = YES;
    return f;
}
@end

@implementation NSImage
+ (instancetype)imageNamed:(NSString *)name {
    NSImage *img = [[NSImage alloc] init];
    img->_name = [name UTF8String];
    return img;
}
@end

@implementation NSView
- (instancetype)init {
    self = [super init];
    if (self) {
        _frame = NSMakeRect(0, 0, 0, 0);
        _handle = mac_view_create();
    }
    return self;
}
- (instancetype)initWithFrame:(NSRect)frame {
    self = [super init];
    if (self) {
        _frame = frame;
        _handle = mac_view_create();
    }
    return self;
}
- (void)addSubview:(NSView *)view {
    if (!view || !view->_handle) return;
    view->_superview = self;
    mac_view_add_subview(_handle, view->_handle);
    if (view->_frame.size.width > 0 || view->_frame.size.height > 0) {
        mac_view_set_frame(view->_handle,
                           (int)view->_frame.origin.x,
                           (int)view->_frame.origin.y,
                           (int)view->_frame.size.width,
                           (int)view->_frame.size.height,
                           _parentHeight > 0 ? _parentHeight : 320);
    }
}
- (void)setFrame:(NSRect)frame {
    _frame = frame;
    if (_superview && _handle && (frame.size.width > 0 || frame.size.height > 0)) {
        mac_view_set_frame(_handle,
                           (int)frame.origin.x,
                           (int)frame.origin.y,
                           (int)frame.size.width,
                           (int)frame.size.height,
                           _superview->_parentHeight > 0 ? _superview->_parentHeight : 320);
    }
}
- (NSRect)frame {
    return _frame;
}
@end

@implementation NSStackView
- (instancetype)init {
    self = [super init];
    if (self) {
        _handle = mac_stack_create(1, 10);
    }
    return self;
}
- (void)addArrangedSubview:(NSView *)view {
    if (!view || !view->_handle) return;
    int stretch = [view isKindOfClass:[NSTableView class]] ? 1 : 0;
    mac_stack_add_view(_handle, view->_handle, stretch, 0);
}
@end

@implementation NSImageView
@synthesize image = _image;
- (void)setImage:(NSImage *)image {
    _image = image;
    _handle = mac_image_sf_create(image ? image->_name : "NSApplicationIcon",
                                  (int)_frame.size.width,
                                  (int)_frame.size.height,
                                  0);
}
@end

@implementation NSTextField
@synthesize alignment = _alignment;
@synthesize font = _font;
+ (instancetype)labelWithString:(NSString *)str {
    NSTextField *tf = [[NSTextField alloc] init];
    tf->_handle = mac_label_create([str UTF8String], 0, 0);
    return tf;
}
- (void)setFont:(NSFont *)font {
    _font = font;
    if (_handle && font) {
        mac_label_set_font(_handle, (int)font->_size, font->_bold ? 1 : 0, 0);
    }
}
@end

static void _objc_button_trampoline(void *user_data) {
    NSButton *btn = (__bridge NSButton *)user_data;
    if (btn && btn->_target && btn->_action) {
        typedef void (*ActionIMP)(id, SEL, id);
        IMP imp = class_getMethodImplementation(object_getClass(btn->_target), btn->_action);
        if (imp) ((ActionIMP)imp)(btn->_target, btn->_action, btn);
    }
}

@implementation NSButton
@synthesize keyEquivalent = _keyEquivalent;
+ (instancetype)buttonWithTitle:(NSString *)title target:(id)target action:(SEL)action {
    NSButton *b = [[NSButton alloc] init];
    b->_title = title;
    b->_target = target;
    b->_action = action;
    b->_handle = mac_button_create([title UTF8String], 0, (target && action) ? _objc_button_trampoline : NULL, b);
    return b;
}
- (void)setKeyEquivalent:(NSString *)keyEquivalent {
    _keyEquivalent = keyEquivalent;
    if (_keyEquivalent && strcmp([_keyEquivalent UTF8String], "\r") == 0) {
        const char *t = _title ? [_title UTF8String] : "OK";
        _handle = mac_button_create(t, 1, (_target && _action) ? _objc_button_trampoline : NULL, self);
    }
}
@end

@implementation NSTableColumn
@synthesize title = _title;
- (instancetype)initWithIdentifier:(NSString *)identifier {
    self = [super init];
    if (self) {
        _identifier = identifier;
        _title = identifier;
    }
    return self;
}
@end

@implementation NSTableView
- (instancetype)init {
    self = [super init];
    if (self) {
        _colCount = 0;
        _handle = mac_table_create(NULL, 0);
    }
    return self;
}
- (void)addTableColumn:(NSTableColumn *)column {
    if (!column || _colCount >= 32) return;
    _cols[_colCount++] = column->_title ? [column->_title UTF8String] : "";
    _handle = mac_table_create(_cols, _colCount);
}
@end

@implementation NSTabViewItem
@synthesize label = _label;
@synthesize view = _view;
@end

@implementation NSTabView
- (instancetype)init {
    self = [super init];
    if (self) {
        _handle = mac_tabview_create();
    }
    return self;
}
- (void)addTabViewItem:(NSTabViewItem *)item {
    if (!item || !item->_view || !item->_view->_handle) return;
    const char *lbl = item->_label ? [item->_label UTF8String] : "Tab";
    mac_tabview_add_tab(_handle, lbl, item->_view->_handle);
}
@end

@implementation NSDatePicker
- (instancetype)init {
    self = [super init];
    if (self) _handle = mac_datepicker_create();
    return self;
}
@end

@implementation NSColorWell
- (instancetype)init {
    self = [super init];
    if (self) _handle = mac_colorwell_create("#007aff", NULL, NULL);
    return self;
}
@end

@implementation NSAlert
@synthesize messageText = _messageText;
@synthesize informativeText = _informativeText;
- (void)addButtonWithTitle:(NSString *)title { (void)title; }
@end

@implementation NSWindow
@synthesize title = _title;
@synthesize titlebarAppearsTransparent = _titlebarAppearsTransparent;
- (instancetype)initWithContentRect:(NSRect)rect styleMask:(NSWindowStyleMask)mask backing:(NSBackingStoreType)backing defer:(BOOL)flag {
    (void)mask; (void)backing; (void)flag;
    self = [super init];
    if (self) {
        [NSApplication sharedApplication];
        _height = (int)rect.size.height;
        _handle = mac_window_create("Window", (int)rect.size.width, (int)rect.size.height, 0);
        _contentView = [[NSView alloc] initWithFrame:rect];
        _contentView->_parentHeight = _height;
        mac_window_set_content(_handle, _contentView->_handle);
    }
    return self;
}
- (void)setTitle:(NSString *)title {
    _title = title;
    if (_handle && title) mac_window_set_title(_handle, [title UTF8String]);
}
- (NSView *)contentView {
    return _contentView;
}
- (void)makeKeyAndOrderFront:(id)sender {
    (void)sender;
    mac_window_show(_handle);
}
- (int)savePNG:(const char *)path {
    return mac_window_save_png(_handle, path);
}
@end

@implementation NSWindowController
@synthesize window = _window;
- (instancetype)initWithWindow:(NSWindow *)window {
    self = [super init];
    if (self) _window = window;
    return self;
}
- (void)showWindow:(id)sender {
    [_window makeKeyAndOrderFront:sender];
}
@end

static NSApplication *_sharedApp = nil;
@implementation NSApplication
+ (instancetype)sharedApplication {
    if (!_sharedApp) {
        _sharedApp = [[NSApplication alloc] init];
        char *argv0 = (char *)"ObjCApp";
        _sharedApp->_handle = mac_app_init(1, &argv0);
    }
    return _sharedApp;
}
- (void)run {
    mac_app_run(_handle);
}
@end
