/** @odoo-module **/

/** Whether ONLYOFFICE declares a filename's extension as viewable. */
export function isOnlyofficePreviewable(filename, formats) {
    const extension = String(filename || "").split(".").pop()?.toLowerCase();
    if (!extension || extension === String(filename || "").toLowerCase()) {
        return false;
    }
    const format = (formats || []).find((item) => item.name?.toLowerCase() === extension);
    return Boolean(format?.actions?.includes("view"));
}

/** Return a display extension matching Odoo's standard attachment card. */
export function getAttachmentExtension(filename) {
    const name = String(filename || "");
    const dot = name.lastIndexOf(".");
    return dot > 0 && dot < name.length - 1 ? name.slice(dot + 1).toUpperCase() : "";
}

/** Build the existing ONLYOFFICE read-only preview route for a private attachment. */
export function getOnlyofficePreviewUrl(attachment) {
    const contentUrl = `/onlyoffice/file/content/${attachment?.id || 0}`;
    const title = attachment?.name || "attachment";
    return `/onlyoffice/preview?url=${encodeURIComponent(contentUrl)}&title=${encodeURIComponent(title)}`;
}
