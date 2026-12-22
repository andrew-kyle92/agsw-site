import "../scss/site.scss";

import {
  initializeThemeSelector,
} from "./modules/theme";

import {
  initializeNavigation,
} from "./modules/navigation";

import {
  initializeIcons,
} from "./modules/icons";


initializeThemeSelector();
initializeNavigation();
initializeIcons();