// UI theme & layout persistence (Dark-first + Light mode + Customizable Workspace)

const THEME_KEY = 'gsm_theme';
const SIDEBAR_WIDTH_KEY = 'gsm_sidebar_width';
const SIDEBAR_COLLAPSED_KEY = 'gsm_sidebar_collapsed';
const WORKSPACE_LAYOUT_KEY = 'gsm_workspace_layout';

export const DEFAULT_WORKSPACE_LAYOUT = {
    showToolbar: true,
    showChangesPane: true,
    showDiffPane: true,
    showGraphPane: true,
    changesPaneWidth: 310,
    graphPaneWidth: 380,
};

export function getInitialTheme() {
    try {
        const saved = localStorage.getItem(THEME_KEY);
        return saved === 'light' ? 'light' : 'dark';
    } catch (_) {
        return 'dark';
    }
}

export function applyTheme(theme) {
    const next = theme === 'light' ? 'light' : 'dark';
    if (next === 'light') {
        document.documentElement.setAttribute('data-theme', 'light');
    } else {
        document.documentElement.removeAttribute('data-theme');
    }
    try {
        localStorage.setItem(THEME_KEY, next);
    } catch (_) {}
    return next;
}

export function loadLayoutPrefs() {
    let sidebarWidth = 224;
    let sidebarCollapsed = false;
    try {
        const w = parseInt(localStorage.getItem(SIDEBAR_WIDTH_KEY) || '224', 10);
        if (!Number.isNaN(w) && w >= 160 && w <= 420) sidebarWidth = w;
        sidebarCollapsed = localStorage.getItem(SIDEBAR_COLLAPSED_KEY) === 'true';
    } catch (_) {}
    return { sidebarWidth, sidebarCollapsed };
}

export function saveLayoutPrefs({ sidebarWidth, sidebarCollapsed }) {
    try {
        if (typeof sidebarWidth === 'number') {
            localStorage.setItem(SIDEBAR_WIDTH_KEY, String(sidebarWidth));
        }
        if (typeof sidebarCollapsed === 'boolean') {
            localStorage.setItem(SIDEBAR_COLLAPSED_KEY, String(sidebarCollapsed));
        }
    } catch (_) {}
}

export function loadWorkspaceLayout() {
    try {
        const raw = localStorage.getItem(WORKSPACE_LAYOUT_KEY);
        if (!raw) return { ...DEFAULT_WORKSPACE_LAYOUT };
        const parsed = JSON.parse(raw);
        return {
            showToolbar: parsed.showToolbar !== false,
            showChangesPane: parsed.showChangesPane !== false,
            showDiffPane: parsed.showDiffPane !== false,
            showGraphPane: parsed.showGraphPane !== false,
            changesPaneWidth: Math.min(560, Math.max(220, Number(parsed.changesPaneWidth) || 310)),
            graphPaneWidth: Math.min(640, Math.max(260, Number(parsed.graphPaneWidth) || 380)),
        };
    } catch (_) {
        return { ...DEFAULT_WORKSPACE_LAYOUT };
    }
}

export function saveWorkspaceLayout(layout) {
    try {
        localStorage.setItem(WORKSPACE_LAYOUT_KEY, JSON.stringify(layout));
    } catch (_) {}
}
