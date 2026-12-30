# macOS Wireframe & Runtime Compatibility Matrix

Estado actual del emulador ([swift_objc_parser.py](previewer/swift_objc_parser.py) + [macos_runtime_runner.py](runtime/macos_runtime_runner.py)) frente a **SwiftUI**, **Swift (AppKit)** y **Objective-C (AppKit)**.

Leyenda:
- ✅ **Soportado**: Parseado y renderizado interactivo con logging (`NSLog` / `OSLog`).
- 🟡 **Parcial / Aproximado**: Funciona para patrones comunes, faltan variantes o fidelidad exacta.
- ❌ **Pendiente**: Aún no soportado; objetivo de futuras rondas.

---

## 1. Ventana, Chrome y Ciclo de Vida

| Capacidad macOS | SwiftUI | Swift (AppKit) | Objective-C (AppKit) | Estado | Notas / Siguiente paso |
| :--- | :--- | :--- | :--- | :---: | :--- |
| Ventana sin marco + Traffic Lights (Close / Min / Max) | `WindowGroup` / `View` | `NSWindow` | `NSWindow` | ✅ | Traffic lights con hover glyphs y drag en Wayland |
| Redimensionado en 8 bordes y esquinas | `.frame(minWidth:minHeight:)` | `.resizable` | `NSWindowStyleMaskResizable` | ✅ | `startSystemResize` nativo en Wayland + fallback |
| Apariencia Light / Dark / Auto | `.preferredColorScheme(...)` | `NSAppearance` | `NSAppearanceName...` | ✅ | Detección automática desde código u OS |
| Logger independiente estilo Xcode | `print` / `os.Logger` | `os.Logger` (`OSLog`) | `NSLog` | ✅ | Ventana `XcodeConsoleWindow` + `stdout` |
| Múltiples ventanas / Sheets / Popovers / Alerts | `.sheet` / `.popover` / `.alert` | `NSAlert` / `NSPopover` | `NSAlert` / `NSPopover` | ✅ | `QMessageBox`, `Qt.Popup` anclado y `QDialog` Sheet modal |
| Barra de Menús (`NSMenu` / `CommandGroup`) | `Commands` / `CommandMenu` | `NSMenu` / `NSMenuItem` | `NSMenu` / `NSMenuItem` | ✅ | `QMenuBar` + `QMenu` Light/Dark con eventos al logger |
| Toolbar unificada (`NSToolbar` / `.toolbar`) | `.toolbar { ... }` | `NSToolbar` | `NSToolbar` | ✅ | Botones en el lado derecho del titlebar junto al título |

---

## 2. Contenedores y Layout

| Capacidad macOS | SwiftUI | Swift (AppKit) | Objective-C (AppKit) | Estado | Notas / Siguiente paso |
| :--- | :--- | :--- | :--- | :---: | :--- |
| Contenedor Vertical / Horizontal | `VStack` / `HStack` | `NSStackView` | `NSStackView` | ✅ | Soporta orientación horizontal y vertical |
| Z-Stack / Superposición de capas | `ZStack` | Subviews superpuestas | Subviews superpuestas | ✅ | `NSZStackView` en `(0, 0)` con `QGridLayout` y soporte de `alignment:` |
| Split View / Sidebar Liquid Glass | `NavigationSplitView` | `NSSplitView` + `NSGlassEffectView` | `NSSplitView` + `NSVisualEffectView` | ✅ | `QSplitter` draggable + sidebar glass |
| Pestañas (Tabs) | `TabView` + `.tabItem` | `NSTabView` | `NSTabView` | ✅ | Soporta `TabView` y `NSTabViewItem` + `addTabViewItem` |
| Cajas / Secciones con título | `GroupBox` / `Section` | `NSBox` | `NSBox` | ✅ | Renderiza `QGroupBox` nativo |
| Área con Scroll / Formularios | `ScrollView` / `Form` | `NSScrollView` | `NSScrollView` | ✅ | Renderiza `QScrollArea` |
| Separadores y Espaciadores | `Divider()` / `Spacer()` | `NSBox` (`.separator`) | `NSBoxSeparator` | ✅ | Línea horizontal `1px` y espaciador |
| Auto Layout (`NSLayoutConstraint`) | N/A (declarativo) | `NSLayoutConstraint.activate` | `NSLayoutConstraint` | ✅ | Parser extrae anchors + VFL y runtime aplica solver de geometría en canvas AppKit |
| Posicionamiento absoluto (`NSMakeRect` / `NSRect`) | `.position(...)` | `NSRect(...)` | `NSMakeRect(...)` | ✅ | Coordenadas Cocoa (bottom-left) en wireframe y `NSView.frame`/`mac_view_set_frame` en runtime |
| Grids (`LazyVGrid`, `Grid`, `NSGridView`) | `Grid` / `LazyVGrid` | `NSGridView` | `NSGridView` | ✅ | `QGridLayout` 2-col adaptativo |

---

## 3. Controles Nativos Interactivos

| Control | SwiftUI | Swift (AppKit) | Objective-C (AppKit) | Estado | Widget Qt equivalente |
| :--- | :--- | :--- | :--- | :---: | :--- |
| Texto estático / Etiquetas | `Text("...")` / `Label` | `NSTextField(labelWithString:)` | `[NSTextField labelWithString:]` | ✅ | `QLabel` con fuente/peso |
| Campo de texto editable | `TextField` | `NSTextField()` + `placeholderString` | `NSTextField` editable | ✅ | `QLineEdit` |
| Campo de contraseña / búsqueda | `SecureField` | `NSSecureTextField` / `NSSearchField` | `NSSecureTextField` / `NSSearchField` | ✅ | `QLineEdit` (Password / Search) |
| Editor de texto multilínea | `TextEditor` | `NSTextView` | `NSTextView` | ✅ | `QTextEdit` |
| Botones estándar y primarios | `Button("...")` | `NSButton(title:)` | `[NSButton buttonWithTitle:]` | ✅ | `QPushButton` (`#primaryBtn`) |
| Botón con `label:` closure (`Button { } label: { }`) | `Button { } label: { }` | N/A | N/A | ✅ | Extrae `Text`/`Label` del closure |
| Switch / Checkbox / Radio | `Toggle` | `NSSwitch` / `NSButton(.switch/.radio)` | `NSButtonTypeSwitch` / `Radio` | ✅ | `QCheckBox` / `QRadioButton` |
| Selector segmentado | `Picker` (horizontal / `\|`) | `NSSegmentedControl` | `NSSegmentedControl` | ✅ | `MacSegmentedControl` |
| Menú desplegable / ComboBox | `Picker` + `.pickerStyle(.menu)` | `NSComboBox` / `NSPopUpButton` | `NSComboBox` / `NSPopUpButton` | ✅ | `QComboBox` |
| Slider | `Slider(in:)` | `NSSlider` | `NSSlider` | ✅ | `QSlider` |
| Stepper | `Stepper` | `NSStepper` | `NSStepper` | ✅ | `QSpinBox` |
| Barra de progreso | `ProgressView` | `NSProgressIndicator` | `NSProgressIndicator` | ✅ | `QProgressBar` |
| Listas / Tablas / Outline | `List` | `NSOutlineView` / `NSTableView` | `NSOutlineView` / `NSTableView` | ✅ | `QListWidget` + `QTableWidget` multi-columna con headers |
| Imágenes / SF Symbols | `Image(systemName:)` | `NSImageView` | `NSImageView` | ✅ | Diccionario de glifos SF Symbols en tarjeta macOS (distinguiendo `Image("asset")` vs `Image(systemName:)`) |
| Selector de fecha / color | `DatePicker` / `ColorPicker` | `NSDatePicker` / `NSColorWell` | `NSDatePicker` / `NSColorWell` | ✅ | `QDateTimeEdit` + `QColorDialog` |
| Vista Web embebida | `WebView` | `WKWebView` | `WKWebView` | ✅ | `QWebEngineView` cuando está disponible con fallback a `QTextBrowser` + barra URL |

---

## 4. Comparativa Directa de Lenguaje: Objective-C vs Swift (AppKit) vs SwiftUI

Aquí se muestran las diferencias propias de cada lenguaje/paradigma (incluyendo capacidades exclusivas de **Objective-C** que no existen en Swift/SwiftUI y viceversa, marcadas como `N/A`).

| Capacidad / Paradigma | Objective-C (AppKit) | Swift (AppKit) | SwiftUI | Estado en Emulador | Notas |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Sintaxis clásica Cocoa (`[obj msg:arg]`, `@"str"`, `NSMakeRect`)** | ✅ Soportado | N/A | N/A | ✅ | Exclusivo de Objective-C |
| **Objective-C++ (`.mm`) / C puro embebido** | ✅ Nativo | N/A | N/A | ✅ | `clang++ -x objective-c++ -std=c++20` + GNUstep ARC + Qt6 (`tests/e2e_objcpp_suite.mm`) |
| **Runtime dinámico (`NSClassFromString`, `performSelector:`, KVC/KVO, Swizzling)** | ✅ Nativo | 🟡 Limitado (`@objc`) | N/A | ✅ | Verificado `NSClassFromString`, `performSelector:`, KVC, KVO y `method_exchangeImplementations` en `tests/e2e_objc_suite.m` |
| **Controles legacy Cocoa (`NSCell`, `NSMatrix`, `NSForm`, `NSPanel`)** | ✅ Nativo | 🟡 Deprecado | N/A | ✅ | `NSPanel`, `NSCell`, `NSMatrix` y `NSForm` implementados en `AppKit.swift` + verificados en E2E |
| **Carga de `.nib` / `.xib` compilados (`NSNib`)** | ✅ Nativo | ✅ Nativo | N/A | ✅ | Integrado directo en `macos_runtime_runner.py` vía `re_kit.nib_renderer` |
| **Auto Layout programático (`NSLayoutConstraint.activate` / VFL)** | ✅ (`constraintsWithVisualFormat:` / Anchors) | ✅ Anchors | N/A | ✅ | Anchors Swift y VFL ObjC parseados y resueltos en geometría del canvas |
| **Declarativo reactivo (`var body: some View`, `VStack`, `NavigationSplitView`)** | N/A | N/A | ✅ Nativo | ✅ | Exclusivo de SwiftUI (ObjC no tiene SwiftUI) |
| **Estado reactivo (`@State`, `@Binding`, `ForEach`, `if/else` en vistas)** | N/A | N/A | ✅ Nativo | ✅ | `@State`, `@Binding` (`@propertyWrapper` + `@dynamicMemberLookup`), `if`/`else` y `ForEach` |
| **Modificadores encadenados (`.font`, `.frame`, `.tabItem`, `.pickerStyle`, `.badge`)** | N/A | N/A | ✅ Nativo | ✅ | Soportado en patrones de 1 línea y línea siguiente (`.frame` ajusta mínimo en runtime y `.badge` superpone píldora `#ff3b30`) |
| **`ZStack` (Superposición en eje Z)** | N/A | N/A | ✅ Nativo | ✅ | Mapeado a `NSZStackView` usando `QGridLayout` en `(0, 0)` con alineación centrada |
| **SF Symbols (`Image(systemName:)`)** | N/A | N/A | ✅ Nativo | ✅ | Diccionario de glifos SF Symbols en tarjeta macOS con tooltip del símbolo |
| **Estado reactivo (`@State` + `if` + `Toggle(isOn: $...)`)** | N/A | N/A | ✅ Nativo | 🟡 | Enlace reactivo booleano en tiempo real entre `MacSwitch` y bloques condicionales `if` / `if !` |
| **Paneles de archivos (`.fileImporter` / `.fileExporter` / `NSOpenPanel` / `NSSavePanel`)** | ✅ `NSOpenPanel` / `NSSavePanel` | ✅ AppKit | ✅ Nativo | ✅ | Conectado a `QFileDialog.getOpenFileName` / `getSaveFileName` respetando `action_payload` |
| **Indicador de nivel / Ruta / Tokens** | ✅ `NSLevelIndicator` / `NSPathControl` / `NSTokenField` | ✅ AppKit | ✅ Nativo | ✅ | `MacLevelIndicator` (segmentos), `MacPathControl` (breadcrumbs) y `MacTokenField` (chips removibles) |
| **Menús contextuales (`.contextMenu` / `NSMenu`)** | ✅ `NSMenu` | ✅ `NSMenu` | ✅ `.contextMenu` | ✅ | `CustomContextMenu` con `QMenu` estilizado y registro en `OSLog` |
| **Barra de estado (`NSStatusItem` / `MenuBarExtra`)** | ✅ `NSStatusBar` | ✅ `NSStatusItem` | ✅ `MenuBarExtra` | ✅ | `QSystemTrayIcon` con `QMenu` y limpieza automática en `closeEvent` |
| **Debug Gauge (Memoria / CPU) & App Nap** | ✅ Xcode / `NSProcessInfo` | ✅ Xcode / `NSProcessInfo` | ✅ Xcode / `NSProcessInfo` | ✅ | Gauge en vivo (`VmRSS`, pico, CPU%, widgets) en `XcodeConsoleWindow` y suspensión de timers al minimizar/perder foco |
| **Logs nativos del sistema (`NSLog` vs `os.Logger`)** | ✅ `NSLog` | ✅ `os.Logger` / `print` | ✅ `os.Logger` / `print` | ✅ | Capturado en `XcodeConsoleWindow` según extensión |

---

## 5. Galería Visual 1:1 y Equivalencia en Ubuntu (macOS HIG vs. PySide6)

Todas las capturas de Linux se generan automáticamente en `out/crops/` mediante [tests/capture_control_crops.py](tests/capture_control_crops.py). La columna **Original macOS** queda lista para adjuntar screenshots directos de una Mac real junto a su especificación Apple HIG.

| Control macOS | Original macOS (Referencia HIG / Foto Mac) | Cómo se resolvió en Ubuntu (PySide6 / Qt6) | Render Actual en Ubuntu |
| :--- | :--- | :--- | :--- |
| **Botones** (`NSButton` / `Button`) | Push blanco, Prominente azul `#007AFF`, Destructivo rojo `#FF3B30`, Borderless accent *(foto Mac pendiente)* | `QPushButton` + QSS (`#primaryBtn`, `#destructiveBtn`, `#borderlessBtn`, `:disabled`, radio `7px`) | ![Botones](out/crops/ctrl_buttons.png) |
| **Switch** (`NSSwitch` / `Toggle`) | Píldora `36×20` con perilla circular blanca y relleno accent *(foto Mac pendiente)* | `MacSwitch(QAbstractButton)` pintado con `QPainter` + animación `QVariantAnimation` (`140ms`) | ![Switch](out/crops/ctrl_switch.png) |
| **Checkbox** (`NSCheckBox`) | Caja cuadrada con check *(foto Mac pendiente)* | `QCheckBox` nativo estilizado con paleta macOS Light/Dark | ![Checkbox](out/crops/ctrl_checkbox.png) |
| **Radio** (`NSRadioButton`) | Círculo selector exclusivo *(foto Mac pendiente)* | `QRadioButton` nativo estilizado con paleta macOS Light/Dark | ![Radio](out/crops/ctrl_radio.png) |
| **Pop-Up** (`NSPopUpButton` / `Picker(.menu)`) | Botón blanco con badge accent y doble chevron `⌃⌄` *(foto Mac pendiente)* | `MacPopUpButton(QComboBox)` con `QPainter` (badge `#007AFF` + doble chevron `⌃⌄` y popup redondeado) | ![PopUp](out/crops/ctrl_popup.png) |
| **Segmented** (`NSSegmentedControl` / `Picker`) | Píldora translúcida con pastilla deslizante blanca *(foto Mac pendiente)* | `MacSegmentedControl(QWidget)` con animación de pastilla y navegación con flechas `←`/`→` | ![Segmented](out/crops/ctrl_segmented.png) |
| **Slider** (`NSSlider` / `Slider`) | Pista `4px` con tramo recorrido azul y thumb circular `16px` *(foto Mac pendiente)* | `QSlider` con `sub-page` azul `#007AFF` y mapeo float `0..1000` ticks | ![Slider](out/crops/ctrl_slider.png) |
| **Progress Bar** (`ProgressView(value:)`) | Barra lineal delgada de `6px` con relleno accent *(foto Mac pendiente)* | `QProgressBar` con `setFixedHeight(6)` y bordes redondeados `3px` | ![Progress](out/crops/ctrl_progress.png) |
| **Activity Spinner** (`ProgressView()` / `.spinning`) | Indicador radial giratorio de 12 rayitas *(foto Mac pendiente)* | `MacSpinner(QWidget)` con `QTimer` (`80ms`) pintando 12 rayitas radiales con alpha fade | ![Spinner](out/crops/ctrl_spinner.png) |
| **Stepper Entero** (`NSStepper`) | Campo numérico + botones `⌃`/`⌄` con divisor *(foto Mac pendiente)* | `MacStepper(QSpinBox)` pintando botones redondeados y chevrones vectoriales | ![Stepper Int](out/crops/ctrl_stepper_int.png) |
| **Stepper Decimal** (`Stepper(step:)`) | Campo decimal (`0.00`) + botones `⌃`/`⌄` con divisor *(foto Mac pendiente)* | `MacDoubleStepper(QDoubleSpinBox)` con `decimals=2`, `singleStep` y chevrones vectoriales | ![Stepper Dec](out/crops/ctrl_stepper_dec.png) |
| **Search Field** (`NSSearchField` / `.searchable`) | Campo píldora con lupa izquierda y botón limpiar *(foto Mac pendiente)* | `QLineEdit` (`border-radius: 10px`) + `QIcon` lupa vectorial + filtro en vivo sobre `QTableWidget` | ![Search](out/crops/ctrl_search.png) |
| **Tabla** (`NSTableView` / `Table`) | Cabeceras a la izquierda, divisores sutiles, ordenamiento y drag *(foto Mac pendiente)* | `QTableWidget` sin grid, `setSortingEnabled(True)`, `setSectionsMovable(True)` y filas alternadas | ![Table](out/crops/ctrl_table.png) |
| **Calendario** (`NSDatePicker` / `DatePicker`) | Popover claro `#FFFFFF` sin semanas y día seleccionado en círculo azul *(foto Mac pendiente)* | `MacCalendar(QCalendarWidget)` con `QPalette` forzada en popup, `NoVerticalHeader` y `paintCell` circular | ![Calendar](out/crops/ctrl_calendar.png) |
| **Color Panel** (`NSColorPanel` / `ColorPicker`) | Rueda HSV + brillo vertical + sliders RGB + swatches *(foto Mac pendiente)* | `MacColorPanel(QDialog)` con `_ColorWheelWidget`, brillo vertical, sliders RGB, `#Hex` y favoritos | ![ColorPanel](out/crops/ctrl_color_panel.png) |

---

## 6. Controles Pendientes por Implementar (Roadmap)

| Control / Componente macOS | Equivalente planeado en Ubuntu (PySide6 / Qt6) | Estado |
| :--- | :--- | :---: |
| `NSToolbar` / `NSBezierPath` programático | `QToolBar` / `QPainterPath` en C ABI | ✅ |

---

## 7. Evidencia Verificada del Runtime Nativo (Swift 6.4 + GNUstep ObjC + Qt6 ABI)

A diferencia de las secciones 1–5 (correspondientes al parser/runner PySide6 anterior), esta tabla documenta únicamente capacidades compiladas y verificadas directamente sobre binarios ELF nativos (`swiftc -g` + `clang -g` + `libMacOSShimQt.so` + `gnustep-base`):

| Capacidad Nativa | Estado | Evidencia / Test Reproducible |
| :--- | :---: | :--- |
| **SwiftUI `@State` + `@Binding` (`QTest::mouseClick` / `keyClicks`)** | ✅ Verificado | `tests/run_e2e_suite.sh` -> `tests/e2e_swift_suite.swift` |
| **Multi-ventana y menús por ventana (`SwiftUIAppHost.openWindow`)** | ✅ Verificado | `/tmp/test_r1_multiwindow.swift` (`WinAView` + `WinBView` independientes) |
| **Callback Ownership (`mac_view_bind_release`) & `.sheet` sin fugas** | ✅ Verificado | `tests/e2e_swift_suite.swift` + `/tmp/test_p0_ownership.swift` (`liveCount == 1`) |
| **Preservación de foco, cursor y scroll tras re-render `@State`** | ✅ Verificado | `MacOSShim.cpp::setShimContent` |
| **AppKit `NSResponder`, `NSControl`, `NSOpenPanel`, `NSAlert`, `.fullSizeContentView` (`1<<15`)** | ✅ Verificado | `swift_shim/AppKit.swift` + `/tmp/test_p1_appkit.swift` + `EagleViewDesktop` |
| **`Alamofire` (HTTP real vía `FoundationNetworking`) & `GRDB` (SQLite3 real vía `libsqlite3.so.0`)** | ✅ Verificado | `swift_shim/Alamofire.swift`, `swift_shim/GRDB.swift` + `/tmp/test_real_shims.swift` |
| **Objective-C (`clang -g -fobjc-arc`) + GNUstep `libobjc2` + `Foundation` (`NSXMLDocument`, `NSTimer`, `NSRunLoop`)** | ✅ Verificado | `tests/run_e2e_suite.sh` -> `tests/e2e_objc_suite.m` |
| **Proceso mixto Swift ↔ Objective-C (`@_cdecl` + C ABI en mismo binario ELF)** | ✅ Verificado | `tests/run_e2e_suite.sh` -> `tests/mixed_bridge/` |
| **GNOME Shell Wayland Global Menu (`id`, `gen`, `enabled`, `Ornament.CHECK`/`DOT`)** | ✅ Verificado | `MacOSShim.cpp` + `macos-global-menu@fbetancourt.gemini/extension.js` |
| **App Desktop portada de Xcode (`EAGLEView Desktop` `.brd`/`.sch` + `NSOpenPanel`)** | ✅ Verificado (build + preview) | `~/Gemini/eagleview-desktop/` (`preview_brd.png`, `preview_sch.png`) |

> **Alcance y exclusiones explícitas:** Esta matriz refleja únicamente las pruebas ejecutadas arriba. Quedan fuera de este pase: paridad completa de frameworks Apple, `NSToolbar` / `NSBezierPath` programático (pendientes en §6), Objective-C++ / C embebido, fidelidad completa de geometría EAGLE (`<polygon>`, `curve`, `>NAME`/`>VALUE`, `<bus>`, rotación/mirror de pads SMD), e integración interactiva en vivo de GNOME/Wayland (que requiere sesión gráfica).
