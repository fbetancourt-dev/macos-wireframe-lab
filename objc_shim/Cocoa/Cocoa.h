#ifndef COCOA_SHIM_H
#define COCOA_SHIM_H

#import <objc/objc.h>
#import <objc/runtime.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "MacOSShim.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef double CGFloat;
typedef long NSInteger;
typedef unsigned long NSUInteger;

typedef struct _NSPoint { CGFloat x; CGFloat y; } NSPoint;
typedef struct _NSSize { CGFloat width; CGFloat height; } NSSize;
typedef struct _NSRect { NSPoint origin; NSSize size; } NSRect;

static inline NSRect NSMakeRect(CGFloat x, CGFloat y, CGFloat w, CGFloat h) {
    NSRect r = {{x, y}, {w, h}};
    return r;
}

typedef enum : NSUInteger {
    NSWindowStyleMaskTitled = 1 << 0,
    NSWindowStyleMaskClosable = 1 << 1,
    NSWindowStyleMaskMiniaturizable = 1 << 2,
    NSWindowStyleMaskResizable = 1 << 3
} NSWindowStyleMask;

typedef enum : NSUInteger {
    NSBackingStoreBuffered = 2
} NSBackingStoreType;

typedef enum : NSInteger {
    NSTextAlignmentLeft = 0,
    NSTextAlignmentCenter = 1,
    NSTextAlignmentRight = 2
} NSTextAlignment;

#define NSImageNameApplicationIcon @"NSApplicationIcon"

@interface NSObject {
    Class isa;
}
+ (instancetype)alloc;
+ (Class)class;
- (instancetype)init;
- (BOOL)isKindOfClass:(Class)cls;
@end

@interface NSString : NSObject {
@public
    const char *_utf8;
}
+ (instancetype)stringWithUTF8String:(const char *)s;
- (const char *)UTF8String;
@end

@interface NSConstantString : NSObject {
    char *c_string;
    unsigned int len;
}
- (const char *)UTF8String;
@end

@interface NSFont : NSObject {
@public
    CGFloat _size;
    BOOL _bold;
}
+ (instancetype)systemFontOfSize:(CGFloat)size;
+ (instancetype)boldSystemFontOfSize:(CGFloat)size;
@end

@interface NSImage : NSObject {
@public
    const char *_name;
}
+ (instancetype)imageNamed:(NSString *)name;
@end

@interface NSView : NSObject {
@public
    MacViewHandle _handle;
    NSRect _frame;
    int _parentHeight;
    NSView *_superview;
}
- (instancetype)init;
- (instancetype)initWithFrame:(NSRect)frame;
- (void)addSubview:(NSView *)view;
- (void)setFrame:(NSRect)frame;
- (NSRect)frame;
@end

@interface NSStackView : NSView
- (void)addArrangedSubview:(NSView *)view;
@end

@interface NSImageView : NSView {
@public
    NSImage *_image;
}
@property (nonatomic, assign) NSImage *image;
@end

@interface NSTextField : NSView {
@public
    NSTextAlignment _alignment;
    NSFont *_font;
}
@property (nonatomic, assign) NSTextAlignment alignment;
@property (nonatomic, assign) NSFont *font;
+ (instancetype)labelWithString:(NSString *)str;
@end

@interface NSButton : NSView {
@public
    NSString *_keyEquivalent;
    NSString *_title;
    id _target;
    SEL _action;
}
@property (nonatomic, assign) NSString *keyEquivalent;
+ (instancetype)buttonWithTitle:(NSString *)title target:(id)target action:(SEL)action;
@end

@interface NSTableColumn : NSObject {
@public
    NSString *_identifier;
    NSString *_title;
}
@property (nonatomic, assign) NSString *title;
- (instancetype)initWithIdentifier:(NSString *)identifier;
@end

@interface NSTableView : NSView {
@public
    const char *_cols[32];
    int _colCount;
}
- (void)addTableColumn:(NSTableColumn *)column;
@end

@interface NSTabViewItem : NSObject {
@public
    NSString *_label;
    NSView *_view;
}
@property (nonatomic, assign) NSString *label;
@property (nonatomic, assign) NSView *view;
@end

@interface NSTabView : NSView
- (void)addTabViewItem:(NSTabViewItem *)item;
@end

@interface NSDatePicker : NSView
@end

@interface NSColorWell : NSView
@end

@interface NSAlert : NSObject {
@public
    NSString *_messageText;
    NSString *_informativeText;
}
@property (nonatomic, assign) NSString *messageText;
@property (nonatomic, assign) NSString *informativeText;
- (void)addButtonWithTitle:(NSString *)title;
@end

@interface NSWindow : NSObject {
@public
    MacWindowHandle _handle;
    NSView *_contentView;
    NSString *_title;
    BOOL _titlebarAppearsTransparent;
    int _height;
}
@property (nonatomic, assign) NSString *title;
@property (nonatomic, assign) BOOL titlebarAppearsTransparent;
@property (nonatomic, readonly) NSView *contentView;
- (instancetype)initWithContentRect:(NSRect)rect styleMask:(NSWindowStyleMask)mask backing:(NSBackingStoreType)backing defer:(BOOL)flag;
- (void)makeKeyAndOrderFront:(id)sender;
- (int)savePNG:(const char *)path;
@end

@interface NSWindowController : NSObject {
@public
    NSWindow *_window;
}
@property (nonatomic, assign) NSWindow *window;
- (instancetype)initWithWindow:(NSWindow *)window;
- (void)showWindow:(id)sender;
@end

@interface NSApplication : NSObject {
@public
    MacAppHandle _handle;
}
+ (instancetype)sharedApplication;
- (void)run;
@end

#ifdef __cplusplus
}
#endif

#endif /* COCOA_SHIM_H */
