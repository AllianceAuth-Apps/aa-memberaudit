/* Global JS functions and symbols */

"use strict";

/**
 * Set a cookie.
 * @param {string} name Name of the cookie
 * @param {string} value Value of the cookie
 * @param {number} hours Lifetime of the cookie in hours
 */
function setCookie(name, value, hours) {
    const d = new Date();

    d.setTime(d.getTime() + hours * 60 * 60 * 1000);
    let expires = "expires=" + d.toUTCString();
    document.cookie = name + "=" + value + ";" + expires + ";path=/";
}

/**
 * Get value of a cookie.
 * @param {string} name Name of the cookie
 * @returns Value of the cookie or an empty string if the cookie was not found
 * or its value can not be decoded
 */
function getCookie(name) {
    const cname = name + "=";

    // Decode only the matching value: other cookies on the domain
    // may not be URI encoded and would make decoding throw.
    for (const part of document.cookie.split(";")) {
        const c = part.trimStart();
        if (c.startsWith(cname)) {
            try {
                return decodeURIComponent(c.substring(cname.length));
            } catch (e) {
                return "";
            }
        }
    }

    return "";
}

/**
 * Convert a boolean to an icon.
 * @param {*} value true, false or any other value for unknown
 * @returns HTML of the icon
 */
function boolToIcon(value) {
    if (value === true) {
        return '<i class="fas fa-check boolean-icon-true"></i>';
    }
    if (value === false) {
        return '<i class="fas fa-times boolean-icon-false"></i>';
    }
    return '<i class="far fa-question-circle"></i>';
}

/**
 * Convert a table value to a number for summing.
 * @param {*} value Number or string formatted with "," or "$"
 * @returns The number, or 0 for values that are neither number nor string
 */
function parseNumber(value) {
    if (typeof value === "number") return value;
    if (typeof value === "string") return value.replace(/[\$,]/g, "") * 1;
    return 0;
}

/**
 * Sum numbers in column over all pages and write result in footer row.
 * @param {object} api Api object of the datatable
 * @param {number} columnIdx Index number of columns to sum, starts with 0
 * @param {object} formatOptions Options for toLocaleString(), e.g. fraction digits
 */
function dataTableFooterSumColumn(api, columnIdx, formatOptions) {
    const columnTotal = api
        .column(columnIdx)
        .data()
        .reduce((sum, value) => sum + parseNumber(value), 0);

    $(api.column(columnIdx).footer()).html(
        columnTotal.toLocaleString(undefined, formatOptions)
    );
}

/**
 * Show a tab and close the dropdown menu it may be in.
 * @param {string} tabId Id of the tab
 */
function showTab(tabId) {
    const buttons = document.querySelectorAll('button[data-bs-toggle="tab"]');
    const button = Array.from(buttons).find(
        (b) => b.dataset.bsTarget === `#${tabId}`
    );
    if (!button) return;

    bootstrap.Tab.getOrCreateInstance(button).show();

    // Showing a tab from a dropdown item leaves the dropdown open.
    const dropdown = button.closest(".dropdown");
    if (!dropdown) return;
    for (const el of dropdown.querySelectorAll(
        '.dropdown-menu, [data-bs-toggle="dropdown"]'
    )) {
        el.classList.remove("show");
    }
    const toggle = dropdown.querySelector('[data-bs-toggle="dropdown"]');
    if (toggle) toggle.setAttribute("aria-expanded", "false");
}

/**
 * Show the tab the user selected last, or the default tab.
 * @param {string} cookieName Name of the cookie with the last tab id
 * @param {string} defaultTabId Id of the tab to show when there is no cookie
 */
function showLastTab(cookieName, defaultTabId) {
    showTab(getCookie(cookieName) || defaultTabId);
}

/**
 * Store the id of each tab the user selects, for showLastTab.
 * @param {string} cookieName Name of the cookie for the last tab id
 * @param {number} hours Lifetime of the cookie in hours
 */
function rememberTabs(cookieName, hours) {
    const buttons = document.querySelectorAll('button[data-bs-toggle="tab"]');
    for (const button of buttons) {
        button.addEventListener("shown.bs.tab", (event) => {
            const tabId = event.target.dataset.bsTarget.slice(1);
            setCookie(cookieName, tabId, hours);
        });
    }
}
