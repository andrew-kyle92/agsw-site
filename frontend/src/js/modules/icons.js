import {
  createIcons,
  House,
  Car,
  KeyRound,
  BriefcaseBusiness,
  ShieldCheck,
  Check,
} from "lucide";


export function initializeIcons () {
  createIcons({
    icons: {
      House,
      Car,
      KeyRound,
      BriefcaseBusiness,
      ShieldCheck,
      Check,
    },
    
    attrs: {
      "stroke-width": 1.75,
      "aria-hidden": "true",
    },
  });
}