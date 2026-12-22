import Collapse from "bootstrap/js/dist/collapse";


export function initializeNavigation () {
  const navigation = document.getElementById(
    "site-navigation"
  );
  
  const toggle = document.querySelector(
    '[data-bs-target="#site-navigation"]'
  );
  
  if (!navigation || !toggle) {
    return;
  }
  
  const collapse = Collapse.getOrCreateInstance(
    navigation,
    {
      toggle: false,
    }
  );
  
  navigation.addEventListener("keydown", (event) => {
    if (
      event.key === "Escape" &&
      navigation.classList.contains("show") &&
      toggle.offsetParent !== null
    ) {
      collapse.hide();
      toggle.focus();
    }
  });
}