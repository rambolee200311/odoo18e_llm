/** Classify the Create Skill SSE result without confusing persistence and UI navigation. */
export function getCreateSkillOutcome(status, draftAction) {
    // The controller emits skill_draft only after committing the document and version.
    if (draftAction && typeof draftAction === "object") return "persisted";
    if (status === "completed") return "missing_draft";
    if (status === "failed" || status === "incomplete") return status;
    return "unconfirmed";
}

/** Open a committed Draft without turning a navigation failure into a create failure. */
export async function openPersistedSkillDraft(draftAction, openAction, notify) {
    try {
        await openAction(draftAction);
        return true;
    } catch {
        notify("Private Skill 草稿已创建，但无法自动打开表单；请在 My Skills 中查看。", "warning");
        return false;
    }
}
