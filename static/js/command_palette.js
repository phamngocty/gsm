// Command Palette (Ctrl+K) item builder

export function buildPaletteItems({ projects = [], branches = [], selectedProject = null, isGitRepo = false, theme = 'dark' }) {
    const items = [
        { id: 'nav:home', title: 'Về Trang chủ (Dashboard)', meta: 'Điều hướng', action: 'goHome' },
        { id: 'nav:clone', title: 'Clone Repository từ URL', meta: 'Điều hướng', action: 'nav', target: 'clone' },
        { id: 'nav:create', title: 'Tạo Repository mới', meta: 'Điều hướng', action: 'nav', target: 'create' },
        { id: 'nav:gitea', title: 'Mở Kho Gitea', meta: 'Điều hướng', action: 'nav', target: 'gitea_browse' },
        { id: 'nav:github', title: 'Mở Kho GitHub', meta: 'Điều hướng', action: 'nav', target: 'github_browse' },
        { id: 'ui:theme', title: theme === 'dark' ? 'Chuyển sang Light Mode' : 'Chuyển sang Dark Mode', meta: 'Giao diện', action: 'toggleTheme' },
        { id: 'ui:settings', title: 'Mở Cài đặt (Tokens & Fork)', meta: 'Hệ thống', action: 'openSettings' },
    ];

    if (selectedProject && isGitRepo) {
        items.push(
            { id: 'tab:unified', title: 'Tab: Tổng hợp (Changes + Diff + Graph)', meta: selectedProject.name, action: 'tab', target: 'unified' },
            { id: 'tab:branches', title: 'Tab: Nhánh, Tag & Remote', meta: selectedProject.name, action: 'tab', target: 'branches' },
            { id: 'tab:files', title: 'Tab: Cây tệp tin', meta: selectedProject.name, action: 'tab', target: 'files' },
            { id: 'tab:ota', title: 'Tab: Phát hành & OTA Center', meta: selectedProject.name, action: 'tab', target: 'ota' },
            { id: 'git:fetch', title: 'Git: Fetch từ Remote', meta: 'Lệnh Git', action: 'git', target: 'fetch' },
            { id: 'git:pull', title: 'Git: Pull về máy', meta: 'Lệnh Git', action: 'git', target: 'pull' },
            { id: 'git:push', title: 'Git: Push lên Remote', meta: 'Lệnh Git', action: 'git', target: 'push' },
            { id: 'git:stage_all', title: 'Git: Stage tất cả thay đổi', meta: 'Lệnh Git', action: 'stageAll' },
        );
        for (const b of branches) {
            if (!b.current) {
                items.push({
                    id: `branch:${b.name}`,
                    title: `Chuyển nhánh: ${b.name}`,
                    meta: b.remote ? 'Remote Branch' : 'Local Branch',
                    action: 'switchBranch',
                    target: b.name,
                });
            }
        }
    }

    for (const p of projects) {
        items.push({
            id: `proj:${p.id}`,
            title: `Mở dự án: ${p.name}`,
            meta: p.path,
            action: 'selectProject',
            target: p,
        });
    }

    return items;
}
