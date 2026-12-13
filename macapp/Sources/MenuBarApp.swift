import AppKit
import SwiftUI
import UserNotifications

private struct HotEntry: Decodable {
    let name: String
    let url: String
    let language: String
    let starsGained: Int
    let analogy: String
    let fact: String
    let needsReview: Bool

    enum CodingKeys: String, CodingKey {
        case name, url, language, analogy, fact
        case starsGained = "stars_gained"
        case needsReview = "needs_review"
    }

    var owner: String { String(name.split(separator: "/", maxSplits: 1).first ?? "") }
    var repository: String { String(name.split(separator: "/", maxSplits: 1).last ?? "") }
}

private struct DailyFeed: Decodable, Identifiable {
    let version: Int
    let date: String
    let entries: [HotEntry]
    var id: String { date }
}

private final class FeedStore: ObservableObject {
    @Published private(set) var days: [DailyFeed] = []
    @Published private(set) var selectedDate: String?
    @Published private(set) var selectedIndex = 0
    @Published private(set) var hasUnread = false

    var onNewDay: ((DailyFeed) -> Void)?
    var onUnreadChange: (() -> Void)?
    let root: URL
    private var timer: Timer?
    private let defaults = UserDefaults.standard

    init(root: URL) {
        self.root = root
        reload(initial: true)
        timer = Timer.scheduledTimer(withTimeInterval: 8, repeats: true) { [weak self] _ in
            self?.reload()
        }
    }

    var selectedFeed: DailyFeed? { days.first { $0.date == selectedDate } }
    var selectedEntry: HotEntry? {
        guard let feed = selectedFeed, feed.entries.indices.contains(selectedIndex) else { return nil }
        return feed.entries[selectedIndex]
    }

    func reload(initial: Bool = false) {
        let directory = root.appendingPathComponent("data/menu_feed", isDirectory: true)
        let files: [URL]
        do {
            files = try FileManager.default.contentsOfDirectory(at: directory, includingPropertiesForKeys: nil)
        } catch {
            if (error as NSError).code != NSFileNoSuchFileError {
                NSLog("[Radar] 读取热榜目录失败 %@: %@", directory.path, error.localizedDescription)
            }
            files = []
        }

        var loaded: [DailyFeed] = []
        for file in files where file.pathExtension == "json" {
            do {
                let data = try Data(contentsOf: file)
                let feed = try JSONDecoder().decode(DailyFeed.self, from: data)
                guard feed.version == 1, !feed.entries.isEmpty, file.deletingPathExtension().lastPathComponent == feed.date else {
                    NSLog("[Radar] 热榜快照格式无效: %@", file.path)
                    continue
                }
                loaded.append(feed)
            } catch {
                NSLog("[Radar] 读取热榜快照失败 %@: %@", file.path, error.localizedDescription)
            }
        }
        loaded.sort { $0.date > $1.date }
        let previousLatest = days.first?.date
        days = loaded
        if previousLatest != nil && loaded.first?.date != previousLatest {
            selectedDate = loaded.first?.date
            selectedIndex = 0
        } else if selectedDate == nil || !loaded.contains(where: { $0.date == selectedDate }) {
            selectedDate = loaded.first?.date
            selectedIndex = 0
        } else if let feed = selectedFeed, selectedIndex >= feed.entries.count {
            selectedIndex = 0
        }

        let latest = loaded.first?.date
        let viewed = defaults.string(forKey: "lastViewedDate") ?? ""
        let unread = latest.map { $0 > viewed } ?? false
        if unread != hasUnread {
            hasUnread = unread
            onUnreadChange?()
        }

        if !initial, let feed = loaded.first, feed.date != previousLatest,
           feed.date == Self.today(), defaults.string(forKey: "lastNotifiedDate") != feed.date {
            defaults.set(feed.date, forKey: "lastNotifiedDate")
            onNewDay?(feed)
        }
    }

    func select(_ date: String) {
        guard days.contains(where: { $0.date == date }) else { return }
        selectedDate = date
        selectedIndex = 0
    }

    func move(_ offset: Int) {
        guard let feed = selectedFeed else { return }
        let next = selectedIndex + offset
        guard feed.entries.indices.contains(next) else { return }
        selectedIndex = next
    }

    func markViewed() {
        guard let latest = days.first?.date else { return }
        defaults.set(latest, forKey: "lastViewedDate")
        if hasUnread {
            hasUnread = false
            onUnreadChange?()
        }
    }

    static func today() -> String {
        let formatter = DateFormatter()
        formatter.calendar = Calendar(identifier: .gregorian)
        formatter.timeZone = TimeZone(identifier: "Asia/Shanghai")
        formatter.dateFormat = "yyyy-MM-dd"
        return formatter.string(from: Date())
    }
}

private struct RadarPalette {
    let surface: Color
    let raised: Color
    let ink: Color
    let secondary: Color
    let muted: Color
    let line: Color
    let accent: Color

    init(dark: Bool) {
        surface = Color(rgb: dark ? 0x191B20 : 0xFFFFFF)
        raised = Color(rgb: dark ? 0x262A31 : 0xF5F7F9)
        ink = Color(rgb: dark ? 0xF0F2F5 : 0x1A2430)
        secondary = Color(rgb: dark ? 0xB7C0CB : 0x526171)
        muted = Color(rgb: dark ? 0x96A2B0 : 0x687888)
        line = Color(rgb: dark ? 0x353A42 : 0xE0E6EC)
        accent = Color(rgb: dark ? 0x83A9FF : 0x2563EB)
    }
}

private extension Color {
    init(rgb: UInt32) {
        self.init(.sRGB, red: Double((rgb >> 16) & 0xFF) / 255,
                  green: Double((rgb >> 8) & 0xFF) / 255,
                  blue: Double(rgb & 0xFF) / 255, opacity: 1)
    }
}

private struct RadarView: View {
    @ObservedObject var store: FeedStore
    @Environment(\.colorScheme) private var colorScheme
    private var palette: RadarPalette { RadarPalette(dark: colorScheme == .dark) }

    var body: some View {
        VStack(spacing: 0) {
            header
            Rectangle().fill(palette.line).frame(height: 1)
            if let feed = store.selectedFeed, let entry = store.selectedEntry {
                HStack(spacing: 0) {
                    projectColumn(entry, position: store.selectedIndex + 1, count: feed.entries.count)
                        .frame(width: 236, height: 240)
                    Rectangle().fill(palette.line).frame(width: 1, height: 240)
                    explanationColumn(entry)
                        .frame(width: 363, height: 240)
                }
                Rectangle().fill(palette.line).frame(height: 1)
                footer(entry, feed: feed)
            } else {
                VStack(spacing: 8) {
                    Text("还没有可浏览的热榜").font(.system(size: 18, weight: .medium))
                    Text("日报完成后会自动出现在这里").font(.system(size: 13)).foregroundStyle(palette.secondary)
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
            }
        }
        .frame(width: 600, height: 362)
        .background(palette.surface)
        .foregroundStyle(palette.ink)
    }

    private var header: some View {
        HStack(spacing: 10) {
            Image(systemName: "scope")
                .font(.system(size: 18, weight: .regular))
                .foregroundStyle(palette.accent)
            Text(store.selectedDate == FeedStore.today() ? "今日热榜" : "历史热榜")
                .font(.system(size: 15, weight: .medium))
            Spacer()
            Menu {
                ForEach(Array(store.days.prefix(30))) { feed in
                    Button(dateTitle(feed.date)) { store.select(feed.date) }
                }
                if !store.days.isEmpty {
                    Divider()
                    Button("查看全部历史日报") { openReportIndex() }
                }
            } label: {
                HStack(spacing: 8) {
                    Text(store.selectedDate.map(dateTitle) ?? "暂无日期")
                    Image(systemName: "chevron.down").font(.system(size: 10, weight: .medium))
                }
                .font(.system(size: 13))
                .foregroundStyle(palette.ink)
                .padding(.horizontal, 10)
                .frame(height: 32)
                .background(palette.raised, in: RoundedRectangle(cornerRadius: 8))
                .overlay(RoundedRectangle(cornerRadius: 8).stroke(palette.line))
            }
            .menuStyle(.borderlessButton)
            .fixedSize()
            .disabled(store.days.isEmpty)
            Menu {
                Button("退出需求雷达") { NSApp.terminate(nil) }
            } label: {
                Image(systemName: "ellipsis")
                    .font(.system(size: 14))
                    .foregroundStyle(palette.secondary)
                    .frame(width: 24, height: 32)
            }
            .menuStyle(.borderlessButton)
            .fixedSize()
        }
        .padding(.horizontal, 24)
        .frame(height: 60)
    }

    private func projectColumn(_ entry: HotEntry, position: Int, count: Int) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack {
                Text(String(format: "%02d / %d", position, count))
                    .font(.system(size: 12, weight: .medium, design: .monospaced))
                    .monospacedDigit()
                Spacer()
                Text(entry.language).font(.system(size: 12))
            }
            .foregroundStyle(palette.muted)
            Text(entry.owner)
                .font(.system(size: 12))
                .foregroundStyle(palette.secondary)
                .lineLimit(1)
                .padding(.top, 18)
            Text(entry.repository)
                .font(.system(size: 19, weight: .medium))
                .lineLimit(2)
                .truncationMode(.middle)
                .textSelection(.enabled)
                .padding(.top, 2)
            Spacer(minLength: 4)
            Text("+\(entry.starsGained.formatted())")
                .font(.system(size: 28, weight: .medium))
                .monospacedDigit()
                .foregroundStyle(palette.accent)
            Text("GitHub Trending 当天涨星")
                .font(.system(size: 12))
                .foregroundStyle(palette.muted)
                .padding(.top, 2)
        }
        .padding(.horizontal, 24)
        .padding(.vertical, 22)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
    }

    private func explanationColumn(_ entry: HotEntry) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            Text(entry.analogy.isEmpty ? "项目介绍" : "一句话看懂")
                .font(.system(size: 12))
                .foregroundStyle(palette.muted)
            Text(entry.analogy.isEmpty ? entry.fact : entry.analogy)
                .font(.system(size: 18, weight: .medium))
                .lineSpacing(4)
                .lineLimit(3)
                .help(entry.analogy.isEmpty ? entry.fact : entry.analogy)
                .padding(.top, 12)
            Spacer(minLength: 8)
            if !entry.analogy.isEmpty {
                Rectangle().fill(palette.line).frame(height: 1)
                Text("它实际做什么")
                    .font(.system(size: 12))
                    .foregroundStyle(palette.muted)
                    .padding(.top, 12)
                Text(entry.fact)
                    .font(.system(size: 13))
                    .foregroundStyle(palette.secondary)
                    .lineSpacing(2)
                    .lineLimit(3)
                    .help(entry.fact)
                    .padding(.top, 6)
            }
            if entry.needsReview {
                Text("介绍待核验")
                    .font(.system(size: 12))
                    .foregroundStyle(palette.muted)
                    .padding(.top, 6)
            }
        }
        .padding(.horizontal, 24)
        .padding(.vertical, 22)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
    }

    private func footer(_ entry: HotEntry, feed: DailyFeed) -> some View {
        HStack(spacing: 20) {
            Button("打开项目 ↗") { openURL(entry.url) }
                .foregroundStyle(palette.accent)
            Button("完整日报") { openReport(feed.date) }
                .foregroundStyle(palette.secondary)
            Spacer()
            arrowButton("chevron.left", label: "上一条", disabled: store.selectedIndex == 0) { store.move(-1) }
            arrowButton("chevron.right", label: "下一条", disabled: store.selectedIndex == feed.entries.count - 1) { store.move(1) }
            Text("← →").font(.system(size: 12)).foregroundStyle(palette.muted)
        }
        .buttonStyle(.plain)
        .font(.system(size: 13))
        .padding(.horizontal, 24)
        .frame(height: 60)
    }

    private func arrowButton(_ symbol: String, label: String, disabled: Bool, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Image(systemName: symbol)
                .font(.system(size: 13, weight: .medium))
                .foregroundStyle(disabled ? palette.muted.opacity(0.5) : palette.ink)
                .frame(width: 32, height: 32)
                .background(palette.raised, in: RoundedRectangle(cornerRadius: 8))
                .overlay(RoundedRectangle(cornerRadius: 8).stroke(palette.line))
        }
        .accessibilityLabel(label)
        .help(label)
        .disabled(disabled)
    }

    private func dateTitle(_ date: String) -> String {
        let input = DateFormatter()
        input.dateFormat = "yyyy-MM-dd"
        input.timeZone = TimeZone(identifier: "Asia/Shanghai")
        guard let value = input.date(from: date) else { return date }
        let output = DateFormatter()
        output.locale = Locale(identifier: "zh_CN")
        output.timeZone = TimeZone(identifier: "Asia/Shanghai")
        output.dateFormat = "M月d日 EEE"
        return output.string(from: value)
    }

    private func openURL(_ address: String) {
        guard let url = URL(string: address), url.scheme == "https", url.host == "github.com" else { return }
        NSWorkspace.shared.open(url)
    }

    private func openReport(_ date: String) {
        let url = store.root.appendingPathComponent("日报/\(date).html")
        NSWorkspace.shared.open(url)
    }

    private func openReportIndex() {
        NSWorkspace.shared.open(store.root.appendingPathComponent("日报/index.html"))
    }
}

private final class AppDelegate: NSObject, NSApplicationDelegate, UNUserNotificationCenterDelegate {
    private var statusItem: NSStatusItem!
    private var popover: NSPopover!
    private var store: FeedStore!
    private var keyMonitor: Any?

    func applicationDidFinishLaunching(_ notification: Notification) {
        if let identifier = Bundle.main.bundleIdentifier,
           NSRunningApplication.runningApplications(withBundleIdentifier: identifier)
            .contains(where: { $0.processIdentifier != ProcessInfo.processInfo.processIdentifier }) {
            NSApp.terminate(nil)
            return
        }
        NSApp.setActivationPolicy(.accessory)
        let rootPath = Bundle.main.object(forInfoDictionaryKey: "RadarProjectRoot") as? String ?? ""
        store = FeedStore(root: URL(fileURLWithPath: rootPath, isDirectory: true))
        store.onNewDay = { [weak self] feed in self?.notify(feed) }
        store.onUnreadChange = { [weak self] in self?.updateStatus() }

        statusItem = NSStatusBar.system.statusItem(withLength: NSStatusItem.variableLength)
        if let button = statusItem.button {
            button.image = NSImage(systemSymbolName: "scope", accessibilityDescription: "GitHub 需求雷达")
            button.imagePosition = .imageLeading
            button.action = #selector(togglePopover)
            button.target = self
            button.toolTip = "GitHub 需求雷达"
        }
        updateStatus()

        popover = NSPopover()
        popover.behavior = .transient
        popover.contentSize = NSSize(width: 600, height: 362)
        popover.contentViewController = NSHostingController(rootView: RadarView(store: store))

        keyMonitor = NSEvent.addLocalMonitorForEvents(matching: .keyDown) { [weak self] event in
            guard let self, self.popover.isShown else { return event }
            switch event.keyCode {
            case 123: self.store.move(-1); return nil
            case 124: self.store.move(1); return nil
            case 53: self.popover.performClose(nil); return nil
            default: return event
            }
        }

        let center = UNUserNotificationCenter.current()
        center.delegate = self
        center.requestAuthorization(options: [.alert, .sound]) { _, error in
            if let error { NSLog("[Radar] 通知授权失败: %@", error.localizedDescription) }
        }
    }

    func applicationWillTerminate(_ notification: Notification) {
        if let keyMonitor { NSEvent.removeMonitor(keyMonitor) }
    }

    @objc private func togglePopover() {
        guard let button = statusItem.button else { return }
        if popover.isShown {
            popover.performClose(nil)
        } else {
            popover.show(relativeTo: button.bounds, of: button, preferredEdge: .minY)
            store.markViewed()
            NSApp.activate(ignoringOtherApps: true)
        }
    }

    private func updateStatus() {
        guard let button = statusItem?.button else { return }
        button.title = store.hasUnread ? "•" : ""
        button.contentTintColor = store.hasUnread ? .systemBlue : .labelColor
    }

    private func notify(_ feed: DailyFeed) {
        let center = UNUserNotificationCenter.current()
        center.getNotificationSettings { settings in
            guard settings.authorizationStatus == .authorized || settings.authorizationStatus == .provisional else { return }
            let content = UNMutableNotificationContent()
            content.title = "今日热榜已就绪"
            content.body = "\(feed.entries.count) 个项目，点击逐条查看"
            let request = UNNotificationRequest(identifier: "daily-\(feed.date)", content: content, trigger: nil)
            center.add(request) { error in
                if let error { NSLog("[Radar] 发送通知失败: %@", error.localizedDescription) }
            }
        }
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, didReceive response: UNNotificationResponse,
                                withCompletionHandler completionHandler: @escaping () -> Void) {
        DispatchQueue.main.async { [weak self] in
            if let self, !self.popover.isShown { self.togglePopover() }
            completionHandler()
        }
    }

    func userNotificationCenter(_ center: UNUserNotificationCenter, willPresent notification: UNNotification,
                                withCompletionHandler completionHandler: @escaping (UNNotificationPresentationOptions) -> Void) {
        completionHandler([.banner, .list])
    }
}

@main
private enum RadarApplication {
    private static let appDelegate = AppDelegate()

    static func main() {
        if CommandLine.arguments.contains("--check-feeds") {
            let rootPath = Bundle.main.object(forInfoDictionaryKey: "RadarProjectRoot") as? String ?? ""
            let store = FeedStore(root: URL(fileURLWithPath: rootPath, isDirectory: true))
            guard let latest = store.days.first else {
                fputs("未找到可读取的菜单栏热榜快照\n", stderr)
                exit(1)
            }
            print("已读取 \(store.days.count) 天；最新 \(latest.date)：\(latest.entries.count) 条")
            return
        }
        let app = NSApplication.shared
        app.delegate = appDelegate
        app.run()
    }
}
