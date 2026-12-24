// Level 1 Example (Objective-C / AppKit): Basic NSWindow with label, image, and buttons
#import <Cocoa/Cocoa.h>

@interface BasicWindowController : NSWindowController
@end

@implementation BasicWindowController

- (instancetype)init {
    NSRect frame = NSMakeRect(0, 0, 480, 320);
    NSWindowStyleMask style = NSWindowStyleMaskTitled |
                              NSWindowStyleMaskClosable |
                              NSWindowStyleMaskMiniaturizable;
    NSWindow *window = [[NSWindow alloc] initWithContentRect:frame
                                                   styleMask:style
                                                     backing:NSBackingStoreBuffered
                                                       defer:NO];
    window.title = @"Level 1 — ObjC Basic Window";
    window.titlebarAppearsTransparent = YES;

    self = [super initWithWindow:window];
    if (self) {
        NSView *content = window.contentView;

        NSImageView *iconView = [[NSImageView alloc] initWithFrame:NSMakeRect(200, 188, 80, 80)];
        iconView.image = [NSImage imageNamed:NSImageNameApplicationIcon];
        [content addSubview:iconView];

        NSTextField *titleLabel = [NSTextField labelWithString:@"Hello from AppKit (Objective-C)"];
        titleLabel.frame = NSMakeRect(40, 140, 400, 26);
        titleLabel.alignment = NSTextAlignmentCenter;
        titleLabel.font = [NSFont boldSystemFontOfSize:16];
        [content addSubview:titleLabel];

        NSTextField *subLabel = [NSTextField labelWithString:@"Cocoa origin is bottom-left (x=0, y=0)."];
        subLabel.frame = NSMakeRect(40, 112, 400, 20);
        subLabel.alignment = NSTextAlignmentCenter;
        subLabel.font = [NSFont systemFontOfSize:12];
        [content addSubview:subLabel];

        NSButton *cancelBtn = [NSButton buttonWithTitle:@"Cancel" target:nil action:nil];
        cancelBtn.frame = NSMakeRect(130, 24, 100, 32);
        [content addSubview:cancelBtn];

        NSButton *okBtn = [NSButton buttonWithTitle:@"Continue" target:nil action:nil];
        okBtn.frame = NSMakeRect(250, 24, 100, 32);
        okBtn.keyEquivalent = @"\r";
        [content addSubview:okBtn];
    }
    return self;
}

@end
