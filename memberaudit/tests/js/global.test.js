/* Tests for memberaudit/static/memberaudit/js/global.js */

"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { describe, test } = require("node:test");
const vm = require("node:vm");

const GLOBAL_JS = path.join(
    __dirname,
    "../../static/memberaudit/js/global.js"
);

/** Stand-in for an element with only classList and attributes. */
class FakeElement {
    constructor(classes = []) {
        this._classes = new Set(classes);
        this._attributes = {};
        this.classList = {
            remove: (name) => this._classes.delete(name),
            contains: (name) => this._classes.has(name),
        };
    }

    setAttribute(name, value) {
        this._attributes[name] = value;
    }

    getAttribute(name) {
        return this._attributes[name];
    }
}

/** Stand-in for an open Bootstrap dropdown with a toggle and a menu. */
class FakeDropdown {
    constructor() {
        this.toggle = new FakeElement(["show"]);
        this.toggle.setAttribute("aria-expanded", "true");
        this.menu = new FakeElement(["show"]);
    }

    querySelectorAll(selector) {
        if (selector !== '.dropdown-menu, [data-bs-toggle="dropdown"]') {
            throw new Error(`Unsupported selector: ${selector}`);
        }
        return [this.menu, this.toggle];
    }

    querySelector(selector) {
        if (selector !== '[data-bs-toggle="dropdown"]') {
            throw new Error(`Unsupported selector: ${selector}`);
        }
        return this.toggle;
    }
}

/** Stand-in for a Bootstrap tab button, optionally inside a dropdown. */
class FakeTabButton {
    constructor(id, dropdown = null) {
        this.dataset = { bsTarget: `#${id}` };
        this.dropdown = dropdown;
        this._listeners = {};
    }

    closest(selector) {
        if (selector !== ".dropdown") {
            throw new Error(`Unsupported selector: ${selector}`);
        }
        return this.dropdown;
    }

    addEventListener(type, listener) {
        (this._listeners[type] ??= []).push(listener);
    }

    /** Fire an event like Bootstrap does after the tab was shown. */
    dispatch(type) {
        for (const listener of this._listeners[type] ?? []) {
            listener({ target: this });
        }
    }
}

/**
 * Cookie jar that behaves like document.cookie in a browser:
 * writing sets one cookie, reading returns all as "a=1; b=2".
 */
class FakeDocument {
    constructor(cookie = "", tabs = []) {
        this._cookies = new Map();
        for (const part of cookie.split(";")) {
            if (part.trim()) this._set(part);
        }
        this.tabs = tabs;
    }

    querySelectorAll(selector) {
        if (selector !== 'button[data-bs-toggle="tab"]') {
            throw new Error(`Unsupported selector: ${selector}`);
        }
        return this.tabs;
    }

    get cookie() {
        return Array.from(this._cookies, ([k, v]) => `${k}=${v}`).join("; ");
    }

    set cookie(value) {
        this._set(value.split(";")[0]);
    }

    _set(pair) {
        const idx = pair.indexOf("=");
        this._cookies.set(pair.slice(0, idx).trim(), pair.slice(idx + 1));
    }
}

/**
 * Stand-in for jQuery: only $(element).html(value),
 * which stores the value in element.html.
 */
function fakeJQuery(element) {
    return {
        html: (value) => {
            element.html = value;
        },
    };
}

/** Stand-in for a DataTables API with one column. */
class FakeDataTableApi {
    constructor(rows) {
        this.rows = rows;
        this.footerElement = {};
    }

    column(idx) {
        return {
            data: () => this.rows,
            footer: () => this.footerElement,
        };
    }
}

/** Stand-in for Bootstrap, which records the ids of the tabs shown. */
function fakeBootstrap() {
    const shownTabIds = [];
    return {
        shownTabIds,
        Tab: {
            getOrCreateInstance: (button) => ({
                show: () => shownTabIds.push(button.dataset.bsTarget.slice(1)),
            }),
        },
    };
}

/** Load global.js like a browser script, with its own document. */
function loadGlobalJs(cookie = "", tabs = []) {
    const context = {
        document: new FakeDocument(cookie, tabs),
        $: fakeJQuery,
        bootstrap: fakeBootstrap(),
    };
    vm.createContext(context);
    vm.runInContext(fs.readFileSync(GLOBAL_JS, "utf8"), context);
    return context;
}

/** Create tab buttons for the given ids, none in a dropdown. */
function tabButtons(ids) {
    return ids.map((id) => new FakeTabButton(id));
}

describe("getCookie", () => {
    test("should return value of matching cookie", () => {
        // given
        const ctx = loadGlobalJs("alpha=1; memberaudit_last_tab_id=assets");
        // when
        const result = ctx.getCookie("memberaudit_last_tab_id");
        // then
        assert.equal(result, "assets");
    });

    test("should return empty string when cookie not found", () => {
        // given
        const ctx = loadGlobalJs("alpha=1");
        // when
        const result = ctx.getCookie("memberaudit_last_tab_id");
        // then
        assert.equal(result, "");
    });

    test("should decode encoded value", () => {
        // given
        const ctx = loadGlobalJs("alpha=hello%20world");
        // when
        const result = ctx.getCookie("alpha");
        // then
        assert.equal(result, "hello world");
    });

    test("should return value when another cookie has a bare %", () => {
        // given
        const ctx = loadGlobalJs("foo=100%; memberaudit_last_tab_id=assets");
        // when
        const result = ctx.getCookie("memberaudit_last_tab_id");
        // then
        assert.equal(result, "assets");
    });

    test("should return empty string when value can not be decoded", () => {
        // given
        const ctx = loadGlobalJs("memberaudit_last_tab_id=100%");
        // when
        const result = ctx.getCookie("memberaudit_last_tab_id");
        // then
        assert.equal(result, "");
    });
});

describe("setCookie", () => {
    test("should store value that getCookie can read back", () => {
        // given
        const ctx = loadGlobalJs();
        // when
        ctx.setCookie("memberaudit_last_tab_id", "skill_sets", 2);
        // then
        assert.equal(ctx.getCookie("memberaudit_last_tab_id"), "skill_sets");
    });
});

describe("boolToIcon", () => {
    test("should return check icon for true", () => {
        // given
        const ctx = loadGlobalJs();
        // when
        const result = ctx.boolToIcon(true);
        // then
        assert.equal(result, '<i class="fas fa-check boolean-icon-true"></i>');
    });

    test("should return cross icon for false", () => {
        // given
        const ctx = loadGlobalJs();
        // when
        const result = ctx.boolToIcon(false);
        // then
        assert.equal(result, '<i class="fas fa-times boolean-icon-false"></i>');
    });

    test("should return question icon for other values", () => {
        // given
        const ctx = loadGlobalJs();
        // when
        const results = [null, undefined, 1, "true"].map(ctx.boolToIcon);
        // then
        for (const result of results) {
            assert.equal(result, '<i class="far fa-question-circle"></i>');
        }
    });
});

describe("parseNumber", () => {
    test("should return number unchanged", () => {
        // given
        const ctx = loadGlobalJs();
        // when
        const result = ctx.parseNumber(1.5);
        // then
        assert.equal(result, 1.5);
    });

    test("should remove thousands separators and dollar sign", () => {
        // given
        const ctx = loadGlobalJs();
        // when
        const result = ctx.parseNumber("$1,234");
        // then
        assert.equal(result, 1234);
    });

    test("should parse negative numbers and decimals", () => {
        // given
        const ctx = loadGlobalJs();
        // when
        const results = ["-1,234", "1,234.5"].map(ctx.parseNumber);
        // then
        assert.deepEqual(results, [-1234, 1234.5]);
    });

    test("should return zero for values that are not number or string", () => {
        // given
        const ctx = loadGlobalJs();
        // when
        const results = [null, undefined, true, {}].map(ctx.parseNumber);
        // then
        assert.deepEqual(results, [0, 0, 0, 0]);
    });

    test("should return NaN for text that is not a number", () => {
        // given
        const ctx = loadGlobalJs();
        // when
        const results = ["abc", "5 ISK"].map(ctx.parseNumber);
        // then
        assert.ok(results.every(Number.isNaN));
    });
});

describe("dataTableFooterSumColumn", () => {
    test("should write sum of numbers into footer", () => {
        // given
        const ctx = loadGlobalJs();
        const api = new FakeDataTableApi([1000, 200, 34]);
        // when
        ctx.dataTableFooterSumColumn(api, 1);
        // then
        assert.equal(api.footerElement.html, (1234).toLocaleString());
    });

    test("should sum formatted number strings", () => {
        // given
        const ctx = loadGlobalJs();
        const api = new FakeDataTableApi(["1,000", "$200", "34"]);
        // when
        ctx.dataTableFooterSumColumn(api, 1);
        // then
        assert.equal(api.footerElement.html, (1234).toLocaleString());
    });

    test("should count other values as zero", () => {
        // given
        const ctx = loadGlobalJs();
        const api = new FakeDataTableApi([5, null, undefined, true]);
        // when
        ctx.dataTableFooterSumColumn(api, 1);
        // then
        assert.equal(api.footerElement.html, "5");
    });

    test("should write zero for an empty column", () => {
        // given
        const ctx = loadGlobalJs();
        const api = new FakeDataTableApi([]);
        // when
        ctx.dataTableFooterSumColumn(api, 1);
        // then
        assert.equal(api.footerElement.html, "0");
    });

    test("should format sum with given options", () => {
        // given
        const ctx = loadGlobalJs();
        const api = new FakeDataTableApi([1000.5, 234]);
        const options = { minimumFractionDigits: 2, maximumFractionDigits: 2 };
        // when
        ctx.dataTableFooterSumColumn(api, 1, options);
        // then
        assert.equal(
            api.footerElement.html,
            (1234.5).toLocaleString(undefined, options)
        );
    });
});

describe("showTab", () => {
    test("should show tab", () => {
        // given
        const ctx = loadGlobalJs("", tabButtons(["mail", "assets"]));
        // when
        ctx.showTab("assets");
        // then
        assert.deepEqual(ctx.bootstrap.shownTabIds, ["assets"]);
    });

    test("should show no tab when tab does not exist", () => {
        // given
        const ctx = loadGlobalJs("", tabButtons(["mail", "assets"]));
        // when
        ctx.showTab("unknown");
        // then
        assert.deepEqual(ctx.bootstrap.shownTabIds, []);
    });

    test("should close dropdown of tab", () => {
        // given
        const dropdown = new FakeDropdown();
        const tabs = [
            new FakeTabButton("mail"),
            new FakeTabButton("attributes", dropdown),
        ];
        const ctx = loadGlobalJs("", tabs);
        // when
        ctx.showTab("attributes");
        // then
        assert.deepEqual(ctx.bootstrap.shownTabIds, ["attributes"]);
        assert.ok(!dropdown.menu.classList.contains("show"));
        assert.ok(!dropdown.toggle.classList.contains("show"));
        assert.equal(dropdown.toggle.getAttribute("aria-expanded"), "false");
    });
});

describe("showLastTab", () => {
    const TAB_IDS = ["mail", "assets", "skill_sets"];

    test("should show tab from cookie", () => {
        // given
        const ctx = loadGlobalJs("last_tab=assets", tabButtons(TAB_IDS));
        // when
        ctx.showLastTab("last_tab", "mail");
        // then
        assert.deepEqual(ctx.bootstrap.shownTabIds, ["assets"]);
    });

    test("should show default tab when there is no cookie", () => {
        // given
        const ctx = loadGlobalJs("", tabButtons(TAB_IDS));
        // when
        ctx.showLastTab("last_tab", "mail");
        // then
        assert.deepEqual(ctx.bootstrap.shownTabIds, ["mail"]);
    });

    test("should show no tab when tab from cookie does not exist", () => {
        // given
        const ctx = loadGlobalJs("last_tab=unknown", tabButtons(TAB_IDS));
        // when
        ctx.showLastTab("last_tab", "mail");
        // then
        assert.deepEqual(ctx.bootstrap.shownTabIds, []);
    });
});

describe("rememberTabs", () => {
    test("should store id of shown tab in cookie", () => {
        // given
        const ctx = loadGlobalJs("", tabButtons(["mail", "assets"]));
        ctx.rememberTabs("last_tab", 2);
        // when
        ctx.document.tabs[1].dispatch("shown.bs.tab");
        // then
        assert.equal(ctx.getCookie("last_tab"), "assets");
    });
});
