// Diff Viewer utilities: Unified/Split rendering and >2000-line / binary guard

export const DIFF_LINE_LIMIT = 2000;

export function countDiffLines(diffDetail) {
    if (!diffDetail || !Array.isArray(diffDetail.hunks)) return 0;
    let total = 0;
    for (const h of diffDetail.hunks) {
        total += Array.isArray(h.lines) ? h.lines.length : 0;
    }
    return total;
}

export function isLargeOrBinaryDiff(diffDetail, forceRenderLargeDiff = false) {
    if (!diffDetail) return false;
    if (diffDetail.is_binary) return true;
    if (!forceRenderLargeDiff && countDiffLines(diffDetail) > DIFF_LINE_LIMIT) {
        return true;
    }
    return false;
}

export function buildSplitRows(hunks) {
    const rows = [];
    if (!Array.isArray(hunks)) return rows;
    for (const hunk of hunks) {
        rows.push({ type: 'hunk', header: hunk.header || '' });
        const lines = hunk.lines || [];
        let i = 0;
        while (i < lines.length) {
            const cur = lines[i];
            if (cur.type === 'context' || cur.type === ' ') {
                rows.push({
                    type: 'pair',
                    left: { ln: cur.old_line || cur.old_ln || '', text: cur.content || '', kind: 'context' },
                    right: { ln: cur.new_line || cur.new_ln || '', text: cur.content || '', kind: 'context' },
                });
                i++;
            } else if (cur.type === 'del' || cur.type === '-') {
                const dels = [];
                while (i < lines.length && (lines[i].type === 'del' || lines[i].type === '-')) {
                    dels.push(lines[i]);
                    i++;
                }
                const adds = [];
                while (i < lines.length && (lines[i].type === 'add' || lines[i].type === '+')) {
                    adds.push(lines[i]);
                    i++;
                }
                const maxLen = Math.max(dels.length, adds.length);
                for (let k = 0; k < maxLen; k++) {
                    const d = dels[k];
                    const a = adds[k];
                    rows.push({
                        type: 'pair',
                        left: d
                            ? { ln: d.old_line || d.old_ln || '', text: d.content || '', kind: 'del' }
                            : { ln: '', text: '', kind: 'empty' },
                        right: a
                            ? { ln: a.new_line || a.new_ln || '', text: a.content || '', kind: 'add' }
                            : { ln: '', text: '', kind: 'empty' },
                    });
                }
            } else if (cur.type === 'add' || cur.type === '+') {
                rows.push({
                    type: 'pair',
                    left: { ln: '', text: '', kind: 'empty' },
                    right: { ln: cur.new_line || cur.new_ln || '', text: cur.content || '', kind: 'add' },
                });
                i++;
            } else {
                i++;
            }
        }
    }
    return rows;
}
