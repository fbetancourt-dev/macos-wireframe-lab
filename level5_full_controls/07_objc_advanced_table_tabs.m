// Level 5 Example (Objective-C / AppKit): NSTabView + Multi-column NSTableView + NSAlert
#import <Cocoa/Cocoa.h>

@interface AdvancedObjCController : NSWindowController
@end

@implementation AdvancedObjCController

- (instancetype)init {
    NSRect frame = NSMakeRect(0, 0, 640, 440);
    NSWindowStyleMask style = NSWindowStyleMaskTitled | NSWindowStyleMaskClosable | NSWindowStyleMaskResizable;
    NSWindow *window = [[NSWindow alloc] initWithContentRect:frame styleMask:style backing:NSBackingStoreBuffered defer:NO];
    window.title = @"Level 5 — ObjC Table, Tabs & Alert";
    self = [super initWithWindow:window];
    if (self) {
        NSView *content = window.contentView;

        NSTabView *tabs = [[NSTabView alloc] init];

        // Tab 1: Multi-column NSTableView
        NSStackView *tab1View = [[NSStackView alloc] init];
        NSTableView *table = [[NSTableView alloc] init];
        NSTableColumn *col1 = [[NSTableColumn alloc] initWithIdentifier:@"Symbol"];
        col1.title = @"Symbol";
        NSTableColumn *col2 = [[NSTableColumn alloc] initWithIdentifier:@"Arch"];
        col2.title = @"Arch";
        NSTableColumn *col3 = [[NSTableColumn alloc] initWithIdentifier:@"Size"];
        col3.title = @"Size";
        [table addTableColumn:col1];
        [table addTableColumn:col2];
        [table addTableColumn:col3];
        NSButton *alertBtn = [NSButton buttonWithTitle:@"Show Alert" target:nil action:nil];
        [tab1View addArrangedSubview:table];
        [tab1View addArrangedSubview:alertBtn];

        NSTabViewItem *item1 = [[NSTabViewItem alloc] init];
        item1.label = @"Mach-O Symbols";
        item1.view = tab1View;

        // Tab 2: Date & Color
        NSStackView *tab2View = [[NSStackView alloc] init];
        NSDatePicker *dp = [[NSDatePicker alloc] init];
        NSColorWell *cw = [[NSColorWell alloc] init];
        [tab2View addArrangedSubview:dp];
        [tab2View addArrangedSubview:cw];

        NSTabViewItem *item2 = [[NSTabViewItem alloc] init];
        item2.label = @"Inspector";
        item2.view = tab2View;

        [tabs addTabViewItem:item1];
        [tabs addTabViewItem:item2];
        [content addSubview:tabs];

        NSAlert *alert = [[NSAlert alloc] init];
        alert.messageText = @"Binary Inspection Complete";
        alert.informativeText = @"Parsed 3 Mach-O symbol columns natively in Objective-C mode.";
        [alert addButtonWithTitle:@"OK"];
        [alert addButtonWithTitle:@"Export"];
    }
    return self;
}

@end
