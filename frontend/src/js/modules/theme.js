const STORAGE_KEY = "asset-guard.theme";

const PREFERENCES = ["system", "light", "dark"];

const systemTheme = window.matchMedia(
    "(prefers-color-scheme: dark)"
);


export function getThemePreference() {
    try {
        const preference = localStorage.getItem(STORAGE_KEY);

        if (PREFERENCES.includes(preference)) {
            return preference;
        }
    } catch {
        // Browser storage may be unavailable.
    }

    return "system";
}


export function resolveTheme(preference) {
    if (preference === "system") {
        return systemTheme.matches ? "dark" : "light";
    }

    return preference;
}


export function applyTheme(preference) {
    if (!PREFERENCES.includes(preference)) {
        preference = "system";
    }

    const root = document.documentElement;

    root.dataset.themePreference = preference;
    root.dataset.bsTheme = resolveTheme(preference);
}


export function setThemePreference(preference) {
    if (!PREFERENCES.includes(preference)) {
        return;
    }

    applyTheme(preference);

    try {
        localStorage.setItem(STORAGE_KEY, preference);
    } catch {
        // The theme can still be applied to this page.
    }
}


export function initializeThemeSelector() {
    const selector = document.querySelector(
        "[data-theme-selector]"
    );

    const root = document.documentElement;

    const preference =
        root.dataset.themePreference || getThemePreference();

    applyTheme(preference);

    if (selector) {
        selector.value = preference;

        selector.addEventListener("change", (event) => {
            setThemePreference(event.target.value);
        });
    }

    systemTheme.addEventListener("change", () => {
        if (root.dataset.themePreference === "system") {
            applyTheme("system");
        }
    });
}