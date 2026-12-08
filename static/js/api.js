// API client, toast notifications, and smart Git error hints

export function toast(msg, type = 'info') {
    const c = document.getElementById('toast-container');
    if (!c) return;
    const el = document.createElement('div');
    el.className = `toast ${type}`;
    el.textContent = msg;
    c.appendChild(el);
    setTimeout(() => {
        el.style.opacity = '0';
        el.style.transition = 'opacity 0.2s';
        setTimeout(() => el.remove(), 220);
    }, 3400);
}

export function parseGitErrorHint(raw) {
    const msg = String(raw || '');
    const hints = [
        {
            match: /(large files detected|exceeds.*file size limit|gh001)/i,
            hint: 'GitHub từ chối vì có FILE VƯỢT QUÁ 100 MB. Hãy gỡ file lớn (.apk, .zip >100MB) khỏi lịch sử commit.',
        },
        {
            match: /(push declined due to repository rule violations|push protection|cannot contain secrets|secret-scanning|gh013)/i,
            hint: 'GitHub chặn Push vì phát hiện Secret/API Key trong commit. Mở link unblock trong log hoặc xóa secret khỏi commit.',
        },
        {
            match: /(non-fast-forward|rejected|fetch first|failed to push some refs)/i,
            hint: 'Remote có commit mới hơn cục bộ. Hãy bấm Pull trước rồi Push lại.',
        },
        {
            match: /(index\.lock|another git process)/i,
            hint: 'Tệp .git/index.lock đang bị khóa. Hãy bấm Mở khóa Git (Unlock) rồi thử lại.',
        },
        {
            match: /(authentication failed|invalid username or password|could not read username|403)/i,
            hint: 'Lỗi xác thực Token/Mật khẩu. Kiểm tra lại Token trong Cài đặt -> Dịch vụ & Token.',
        },
    ];
    for (const h of hints) {
        if (h.match.test(msg)) return `${msg}\n\nGợi ý: ${h.hint}`;
    }
    return msg;
}

export async function api(url, opts = {}) {
    const resp = await fetch(url, {
        headers: { 'Content-Type': 'application/json', ...(opts.headers || {}) },
        ...opts,
    });
    const text = await resp.text();
    let data = {};
    try {
        data = text ? JSON.parse(text) : {};
    } catch (_) {
        data = { error: text || `HTTP ${resp.status}` };
    }
    if (!resp.ok) {
        const err = new Error(data.error || data.stderr || `HTTP ${resp.status}`);
        err.data = data;
        err.status = resp.status;
        throw err;
    }
    return data;
}

export async function gitCmd(projectId, cmd, body = {}) {
    return api(`/api/projects/${projectId}/git/${cmd}`, {
        method: 'POST',
        body: JSON.stringify(body),
    });
}
