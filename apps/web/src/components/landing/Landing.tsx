"use client";

import Link from "next/link";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { Icon, Mark } from "@/components/Icon";
import { TourTriggerButton } from "@/components/tour/TourTriggerButton";
import type { UiLanguage } from "@/lib/api/types";
import { useT } from "@/lib/i18n/language";
import { Touchstone } from "./Touchstone";

type Copy = {
  nav: { login: string; register: string };
  hero: { title: string; body: string; register: string; login: string; karigar: string; demo: string };
  stone: { shop: string; karigar: string; matched: string; weight: string; signed: string; label: string };
  compare: { title: string; today: string; with: string; rows: [string, string, string][] };
  how: { title: string; steps: [string, string][] };
  who: { title: string; jeweller: { title: string; points: string[] }; karigar: { title: string; points: string[] } };
  promise: { title: string; items: [string, string][] };
  cta: { title: string; body: string; register: string; login: string };
  foot: string;
};

/** Demo builds (offline sample, or a demo deployment) point visitors straight at the demo accounts. */
const DEMO = process.env.NEXT_PUBLIC_DEMO_MODE === "true" || !process.env.NEXT_PUBLIC_API_BASE;

const COPY: Record<UiLanguage, Copy> = {
  "en-IN": {
    nav: { login: "Log in", register: "Register your shop" },
    hero: {
      title: "Every gram, written by both hands.",
      body: "SonaSetu is the job-work khata the jeweller and the karigar keep together. Both weigh the gold, both sign, and the account is squared the day the piece comes back, not at month end.",
      register: "Register your shop",
      login: "Log in",
      demo: "Try the demo",
      karigar: "Karigar? Ask your jeweller to add your number. SonaSetu is free for karigars.",
    },
    stone: { shop: "Shop's reading", karigar: "Karigar's reading", matched: "Matched", weight: "50.000 g, 22K", signed: "Signed by both", label: "Two readings, taken without seeing each other, on the same touchstone." },
    compare: {
      title: "What changes at the counter",
      today: "Today",
      with: "With SonaSetu",
      rows: [
        ["Weight at handover", "Written on a slip one side keeps", "Recorded by both, compared in seconds"],
        ["Wastage", "Agreed by word of mouth", "Signed before work starts, shown as part of pay"],
        ["Accounts", "Squared at month end, from memory", "Squared the day the piece returns"],
        ["Wedding dates", "Chased by phone", "Planned back from the occasion date"],
        ["Labour payment", "Weeks later, often in cash", "UPI the same day, on his record"],
      ],
    },
    how: {
      title: "How a job moves",
      steps: [
        ["Issue", "Shop and karigar each weigh the gold. Neither sees the other's number until both are in. If they differ, they re-weigh together on the spot."],
        ["Make", "Each stage is marked done and the karigar confirms it on his phone, in his language. The customer sees progress, never weights or rates."],
        ["Return", "The finished piece and the scrap are weighed the same blind way, purity and stones included."],
        ["Settle", "One statement in fine gold: what went out, what came back, what the allowance covers, what he earned. Both sign, then labour goes by UPI."],
      ],
    },
    who: {
      title: "Built for both sides of the counter",
      jeweller: { title: "For the jeweller", points: ["Every issue and return on record, with the scale and the day's check weight", "A fair-loss benchmark against your own signed jobs", "See which karigars have room before wedding season", "Delivery dates planned back from the occasion"] },
      karigar: { title: "For the karigar", points: ["Your own reading at every handover, never just a tick on theirs", "One khata across every jeweller you work for, in your language", "What each job really paid you, wastage margin included", "A work record you can show a new jeweller or a bank"] },
    },
    promise: {
      title: "Rules the app keeps, even when no one is watching",
      items: [
        ["Nothing signs itself", "No entry or settlement is final until both people sign it. Silence is never a yes."],
        ["Fine gold, to the milligram", "Every balance is counted in pure gold, so a change in karat can't hide inside wastage."],
        ["The record can't be rewritten", "Signed entries are chained by hash. A mistake is fixed by a new entry both sign."],
        ["Assistants draft, people decide", "AI helpers remind, read out and prepare papers. They can never sign, pay or change a balance."],
      ],
    },
    cta: { title: "Start with your next order", body: "Register your shop, add your scale and your karigars, and issue the next job on SonaSetu.", register: "Register your shop", login: "Log in" },
    foot: "SonaSetu, the gold job-work ledger. Made in India.",
  },
  "hi-IN": {
    nav: { login: "लॉग इन", register: "अपनी दुकान जोड़ें" },
    hero: {
      title: "हर ग्राम, दोनों हाथों से लिखा।",
      body: "सोनासेतु वह जॉब-वर्क खाता है जिसे जौहरी और कारीगर साथ रखते हैं। दोनों सोना तौलते हैं, दोनों दस्तखत करते हैं, और हिसाब उसी दिन बराबर होता है जिस दिन गहना लौटता है, महीने के आख़िर में नहीं।",
      register: "अपनी दुकान जोड़ें",
      login: "लॉग इन",
      demo: "डेमो आज़माएँ",
      karigar: "कारीगर हैं? अपने जौहरी से अपना नंबर जोड़ने को कहें। कारीगरों के लिए सोनासेतु मुफ़्त है।",
    },
    stone: { shop: "दुकान की तौल", karigar: "कारीगर की तौल", matched: "मिल गया", weight: "50.000 g, 22K", signed: "दोनों के दस्तखत", label: "एक ही कसौटी पर दो तौल, एक-दूसरे को देखे बिना।" },
    compare: {
      title: "काउंटर पर क्या बदलता है",
      today: "आज",
      with: "सोनासेतु के साथ",
      rows: [
        ["सौंपते समय वज़न", "एक पर्ची पर, जो एक ही पक्ष रखता है", "दोनों दर्ज करते हैं, सेकंडों में मिलान"],
        ["घटत", "ज़ुबानी तय", "काम से पहले दस्तखत, मज़दूरी का हिस्सा दिखता है"],
        ["हिसाब", "महीने के आख़िर में, याद से", "गहना लौटने के दिन ही"],
        ["शादी की तारीख़", "फ़ोन पर पीछा", "मौक़े की तारीख़ से पीछे की योजना"],
        ["मज़दूरी", "हफ़्तों बाद, अक्सर नकद", "उसी दिन UPI, उसके रिकॉर्ड में"],
      ],
    },
    how: {
      title: "एक काम कैसे चलता है",
      steps: [
        ["सौंपना", "दुकान और कारीगर दोनों अलग-अलग तौलते हैं। दोनों की तौल आने तक कोई दूसरे का अंक नहीं देखता। फ़र्क हो तो वहीं साथ में दोबारा तौलते हैं।"],
        ["बनाना", "हर चरण पूरा दर्ज होता है और कारीगर अपनी भाषा में अपने फ़ोन पर उसकी पुष्टि करता है। ग्राहक प्रगति देखता है, वज़न या दाम नहीं।"],
        ["लौटाना", "तैयार गहना और कतरन उसी अंधे तरीक़े से तौले जाते हैं, शुद्धता और नग समेत।"],
        ["हिसाब", "शुद्ध सोने में एक बयान: क्या गया, क्या लौटा, घटत कितनी, कमाई कितनी। दोनों दस्तखत, फिर मज़दूरी UPI से।"],
      ],
    },
    who: {
      title: "काउंटर के दोनों तरफ़ के लिए",
      jeweller: { title: "जौहरी के लिए", points: ["हर सौंपना और लौटाना रिकॉर्ड पर, तराज़ू और दिन की जाँच समेत", "अपने ही दस्तखत वाले कामों से घटत की तुलना", "शादी के मौसम से पहले देखें कौन कारीगर ख़ाली है", "मौक़े की तारीख़ से तय डिलीवरी"] },
      karigar: { title: "कारीगर के लिए", points: ["हर बार आपकी अपनी तौल, उनकी पर्ची पर सिर्फ़ हाँ नहीं", "हर जौहरी के साथ एक ही खाता, आपकी भाषा में", "हर काम से असल कमाई, घटत की बचत समेत", "काम का रिकॉर्ड, जो नए जौहरी या बैंक को दिखा सकें"] },
    },
    promise: {
      title: "नियम जो ऐप हमेशा मानता है",
      items: [
        ["कुछ अपने आप पक्का नहीं होता", "दोनों के दस्तखत बिना कोई एंट्री या हिसाब पक्का नहीं। चुप्पी कभी हाँ नहीं।"],
        ["शुद्ध सोना, मिलीग्राम तक", "हर बाक़ी शुद्ध सोने में, ताकि कैरेट का बदलाव घटत में न छिपे।"],
        ["रिकॉर्ड बदला नहीं जा सकता", "दस्तखत वाली एंट्री हैश से जुड़ी हैं। ग़लती नई एंट्री से सुधरती है, जिस पर दोनों दस्तखत करें।"],
        ["सहायक मसौदा बनाते हैं, फ़ैसला लोग करते हैं", "AI सहायक याद दिलाते, पढ़कर सुनाते और काग़ज़ तैयार करते हैं। वे कभी दस्तखत, भुगतान या बाक़ी नहीं बदल सकते।"],
      ],
    },
    cta: { title: "अगले ऑर्डर से शुरू करें", body: "दुकान जोड़ें, तराज़ू और कारीगर जोड़ें, और अगला काम सोनासेतु पर सौंपें।", register: "अपनी दुकान जोड़ें", login: "लॉग इन" },
    foot: "सोनासेतु, सोने का जॉब-वर्क खाता। भारत में बना।",
  },
  "kn-IN": {
    nav: { login: "ಲಾಗ್ ಇನ್", register: "ನಿಮ್ಮ ಅಂಗಡಿ ನೋಂದಾಯಿಸಿ" },
    hero: {
      title: "ಪ್ರತಿ ಗ್ರಾಂ, ಎರಡೂ ಕೈಗಳಿಂದ ಬರೆದದ್ದು.",
      body: "ಸೋನಾಸೇತು ಆಭರಣ ವ್ಯಾಪಾರಿ ಮತ್ತು ಕಾರಿಗರ್ ಒಟ್ಟಿಗೆ ಇಡುವ ಜಾಬ್-ವರ್ಕ್ ಖಾತೆ. ಇಬ್ಬರೂ ಚಿನ್ನ ತೂಗುತ್ತಾರೆ, ಇಬ್ಬರೂ ಸಹಿ ಮಾಡುತ್ತಾರೆ, ಆಭರಣ ಹಿಂತಿರುಗಿದ ದಿನವೇ ಲೆಕ್ಕ ಚುಕ್ತಾ, ತಿಂಗಳ ಕೊನೆಯಲ್ಲಿ ಅಲ್ಲ.",
      register: "ನಿಮ್ಮ ಅಂಗಡಿ ನೋಂದಾಯಿಸಿ",
      login: "ಲಾಗ್ ಇನ್",
      demo: "ಡೆಮೊ ಪ್ರಯತ್ನಿಸಿ",
      karigar: "ಕಾರಿಗರ್ ಆಗಿದ್ದೀರಾ? ನಿಮ್ಮ ಸಂಖ್ಯೆ ಸೇರಿಸಲು ನಿಮ್ಮ ವ್ಯಾಪಾರಿಗೆ ಹೇಳಿ. ಕಾರಿಗರ್‌ಗಳಿಗೆ ಸೋನಾಸೇತು ಉಚಿತ.",
    },
    stone: { shop: "ಅಂಗಡಿಯ ತೂಕ", karigar: "ಕಾರಿಗರ್‌ನ ತೂಕ", matched: "ಹೊಂದಿಕೆಯಾಯಿತು", weight: "50.000 g, 22K", signed: "ಇಬ್ಬರ ಸಹಿ", label: "ಒಂದೇ ಒರೆಗಲ್ಲಿನ ಮೇಲೆ ಎರಡು ತೂಕ, ಒಬ್ಬರದನ್ನು ಇನ್ನೊಬ್ಬರು ನೋಡದೆ." },
    compare: {
      title: "ಕೌಂಟರ್‌ನಲ್ಲಿ ಏನು ಬದಲಾಗುತ್ತದೆ",
      today: "ಇಂದು",
      with: "ಸೋನಾಸೇತು ಜೊತೆ",
      rows: [
        ["ಹಸ್ತಾಂತರದ ತೂಕ", "ಒಬ್ಬರೇ ಇಡುವ ಚೀಟಿಯ ಮೇಲೆ", "ಇಬ್ಬರೂ ದಾಖಲಿಸುತ್ತಾರೆ, ಕ್ಷಣದಲ್ಲಿ ಹೋಲಿಕೆ"],
        ["ಸವಕಳಿ", "ಬಾಯಿ ಮಾತಿನಲ್ಲಿ", "ಕೆಲಸಕ್ಕೆ ಮೊದಲು ಸಹಿ, ಕೂಲಿಯ ಭಾಗವಾಗಿ ಕಾಣುತ್ತದೆ"],
        ["ಲೆಕ್ಕ", "ತಿಂಗಳ ಕೊನೆಯಲ್ಲಿ, ನೆನಪಿನಿಂದ", "ಆಭರಣ ಹಿಂತಿರುಗಿದ ದಿನವೇ"],
        ["ಮದುವೆ ದಿನಾಂಕ", "ಫೋನ್‌ನಲ್ಲಿ ಬೆನ್ನಟ್ಟುವುದು", "ಸಂದರ್ಭದ ದಿನದಿಂದ ಹಿಂದಕ್ಕೆ ಯೋಜನೆ"],
        ["ಕೂಲಿ ಪಾವತಿ", "ವಾರಗಳ ನಂತರ, ಹೆಚ್ಚಾಗಿ ನಗದು", "ಅದೇ ದಿನ UPI, ಅವರ ದಾಖಲೆಯಲ್ಲಿ"],
      ],
    },
    how: {
      title: "ಒಂದು ಕೆಲಸ ಹೇಗೆ ಸಾಗುತ್ತದೆ",
      steps: [
        ["ಕೊಡುವುದು", "ಅಂಗಡಿ ಮತ್ತು ಕಾರಿಗರ್ ಬೇರೆ ಬೇರೆಯಾಗಿ ತೂಗುತ್ತಾರೆ. ಇಬ್ಬರದೂ ಬರುವವರೆಗೆ ಯಾರೂ ಇನ್ನೊಬ್ಬರ ಅಂಕೆ ನೋಡುವುದಿಲ್ಲ. ವ್ಯತ್ಯಾಸವಿದ್ದರೆ ಅಲ್ಲೇ ಒಟ್ಟಿಗೆ ಮತ್ತೆ ತೂಗುತ್ತಾರೆ."],
        ["ಮಾಡುವುದು", "ಪ್ರತಿ ಹಂತ ಮುಗಿದಿದೆ ಎಂದು ದಾಖಲಾಗುತ್ತದೆ ಮತ್ತು ಕಾರಿಗರ್ ತನ್ನ ಭಾಷೆಯಲ್ಲಿ ತನ್ನ ಫೋನ್‌ನಲ್ಲಿ ಅದನ್ನು ದೃಢೀಕರಿಸುತ್ತಾರೆ. ಗ್ರಾಹಕರಿಗೆ ಪ್ರಗತಿ ಕಾಣುತ್ತದೆ, ತೂಕ ಅಥವಾ ದರ ಅಲ್ಲ."],
        ["ಹಿಂತಿರುಗಿಸುವುದು", "ಸಿದ್ಧ ಆಭರಣ ಮತ್ತು ತುಂಡುಗಳನ್ನು ಅದೇ ಕುರುಡು ರೀತಿಯಲ್ಲಿ ತೂಗಲಾಗುತ್ತದೆ, ಶುದ್ಧತೆ ಮತ್ತು ಕಲ್ಲುಗಳ ಸಹಿತ."],
        ["ಲೆಕ್ಕ", "ಶುದ್ಧ ಚಿನ್ನದಲ್ಲಿ ಒಂದೇ ಹೇಳಿಕೆ: ಏನು ಹೋಯಿತು, ಏನು ಬಂತು, ಸವಕಳಿ ಎಷ್ಟು, ಗಳಿಕೆ ಎಷ್ಟು. ಇಬ್ಬರ ಸಹಿ, ನಂತರ UPI ಮೂಲಕ ಕೂಲಿ."],
      ],
    },
    who: {
      title: "ಕೌಂಟರ್‌ನ ಎರಡೂ ಕಡೆಗೆ",
      jeweller: { title: "ಆಭರಣ ವ್ಯಾಪಾರಿಗೆ", points: ["ಪ್ರತಿ ಕೊಡು-ಪಡೆ ದಾಖಲೆಯಲ್ಲಿ, ತಕ್ಕಡಿ ಮತ್ತು ದಿನದ ಪರೀಕ್ಷಾ ತೂಕದೊಂದಿಗೆ", "ನಿಮ್ಮದೇ ಸಹಿ ಮಾಡಿದ ಕೆಲಸಗಳೊಂದಿಗೆ ನಷ್ಟದ ಹೋಲಿಕೆ", "ಮದುವೆ ಕಾಲಕ್ಕೆ ಮೊದಲು ಯಾವ ಕಾರಿಗರ್ ಖಾಲಿ ಎಂದು ನೋಡಿ", "ಸಂದರ್ಭದ ದಿನದಿಂದ ಯೋಜಿಸಿದ ಡೆಲಿವರಿ"] },
      karigar: { title: "ಕಾರಿಗರ್‌ಗೆ", points: ["ಪ್ರತಿ ಬಾರಿ ನಿಮ್ಮದೇ ತೂಕ, ಅವರ ಚೀಟಿಗೆ ಕೇವಲ ಹೌದು ಅಲ್ಲ", "ಎಲ್ಲ ವ್ಯಾಪಾರಿಗಳೊಂದಿಗೆ ಒಂದೇ ಖಾತೆ, ನಿಮ್ಮ ಭಾಷೆಯಲ್ಲಿ", "ಪ್ರತಿ ಕೆಲಸದ ನಿಜವಾದ ಗಳಿಕೆ, ಸವಕಳಿ ಉಳಿತಾಯ ಸಹಿತ", "ಹೊಸ ವ್ಯಾಪಾರಿ ಅಥವಾ ಬ್ಯಾಂಕ್‌ಗೆ ತೋರಿಸಬಹುದಾದ ಕೆಲಸದ ದಾಖಲೆ"] },
    },
    promise: {
      title: "ಆಪ್ ಯಾವಾಗಲೂ ಪಾಲಿಸುವ ನಿಯಮಗಳು",
      items: [
        ["ಯಾವುದೂ ತಾನಾಗಿ ಸಹಿಯಾಗುವುದಿಲ್ಲ", "ಇಬ್ಬರೂ ಸಹಿ ಮಾಡುವವರೆಗೆ ಯಾವ ನಮೂದು ಅಥವಾ ಲೆಕ್ಕ ಅಂತಿಮವಲ್ಲ. ಮೌನ ಎಂದಿಗೂ ಒಪ್ಪಿಗೆಯಲ್ಲ."],
        ["ಶುದ್ಧ ಚಿನ್ನ, ಮಿಲಿಗ್ರಾಂವರೆಗೆ", "ಪ್ರತಿ ಬಾಕಿ ಶುದ್ಧ ಚಿನ್ನದಲ್ಲಿ, ಕ್ಯಾರೆಟ್ ಬದಲಾವಣೆ ಸವಕಳಿಯಲ್ಲಿ ಅಡಗದಂತೆ."],
        ["ದಾಖಲೆಯನ್ನು ಬದಲಿಸಲಾಗದು", "ಸಹಿ ಮಾಡಿದ ನಮೂದುಗಳು ಹ್ಯಾಶ್‌ನಿಂದ ಜೋಡಿಸಲ್ಪಟ್ಟಿವೆ. ತಪ್ಪನ್ನು ಇಬ್ಬರೂ ಸಹಿ ಮಾಡುವ ಹೊಸ ನಮೂದಿನಿಂದ ಸರಿಪಡಿಸಲಾಗುತ್ತದೆ."],
        ["ಸಹಾಯಕರು ಕರಡು ಮಾಡುತ್ತಾರೆ, ನಿರ್ಧಾರ ಜನರದು", "AI ಸಹಾಯಕರು ನೆನಪಿಸುತ್ತಾರೆ, ಓದಿ ಹೇಳುತ್ತಾರೆ, ಕಾಗದ ಸಿದ್ಧಪಡಿಸುತ್ತಾರೆ. ಅವರು ಎಂದಿಗೂ ಸಹಿ, ಪಾವತಿ ಅಥವಾ ಬಾಕಿ ಬದಲಿಸಲಾರರು."],
      ],
    },
    cta: { title: "ಮುಂದಿನ ಆರ್ಡರ್‌ನಿಂದ ಆರಂಭಿಸಿ", body: "ಅಂಗಡಿ ನೋಂದಾಯಿಸಿ, ತಕ್ಕಡಿ ಮತ್ತು ಕಾರಿಗರ್‌ಗಳನ್ನು ಸೇರಿಸಿ, ಮುಂದಿನ ಕೆಲಸವನ್ನು ಸೋನಾಸೇತುವಿನಲ್ಲಿ ಕೊಡಿ.", register: "ನಿಮ್ಮ ಅಂಗಡಿ ನೋಂದಾಯಿಸಿ", login: "ಲಾಗ್ ಇನ್" },
    foot: "ಸೋನಾಸೇತು, ಚಿನ್ನದ ಜಾಬ್-ವರ್ಕ್ ಖಾತೆ. ಭಾರತದಲ್ಲಿ ತಯಾರಿಸಲಾಗಿದೆ.",
  },
};

export function Landing() {
  const { lang } = useT();
  const c = COPY[lang];
  return (
    <div className="min-h-screen bg-paper" lang={lang}>
      <header className="sticky top-0 z-20 border-b border-paper-line/80 bg-paper/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-5 py-3.5">
          <Link href="/" className="flex items-center gap-2.5 rounded-xl transition-opacity hover:opacity-90">
            <Mark className="h-10 w-10" />
            <span className="font-display text-[1.65rem] leading-none text-ink">SonaSetu</span>
          </Link>
          <div className="flex items-center gap-2">
            <TourTriggerButton variant="pill" label="Take a Tour" />
            <span className="hidden sm:block">
              <LanguageSwitcher />
            </span>
            <Link href="/login" data-tour="landing-login" className="btn-secondary min-h-[42px] px-4 text-sm">
              {c.nav.login}
            </Link>
          </div>
        </div>
      </header>
      <div className="px-5 pt-3 sm:hidden">
        <LanguageSwitcher />
      </div>

      {/* hero */}
      <section className="mx-auto grid max-w-6xl items-center gap-10 px-5 pb-16 pt-8 md:grid-cols-[1.05fr_1fr] md:pt-14">
        <div className="max-w-[34rem] animate-fadeIn" data-tour="landing-hero">
          <p className="mb-3 inline-flex items-center gap-2 rounded-full border border-paper-sand bg-paper-card px-3 py-1 text-xs font-semibold uppercase tracking-[0.12em] text-bahi-700">
            Dual-Signed Gold Khata
          </p>
          <h1 className="font-display text-[2.6rem] leading-[1.08] text-ink sm:text-[3.5rem]">{c.hero.title}</h1>
          <p className="mt-5 text-lg leading-relaxed text-kasauti-600 sm:text-xl">{c.hero.body}</p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/signup" className="btn-primary min-h-[52px] px-6 text-lg">
              {c.hero.register}
            </Link>
            {DEMO ? (
              <Link href="/login#demo" className="btn-secondary min-h-[52px] px-6 text-lg">
                {c.hero.demo}
              </Link>
            ) : (
              <Link href="/login" className="btn-secondary min-h-[52px] px-6 text-lg">
                {c.hero.login}
              </Link>
            )}
            <TourTriggerButton variant="button" label="Take a Tour" className="min-h-[52px] px-5 text-base" />
          </div>
          <p className="mt-5 max-w-md text-[15px] text-kasauti-600">{c.hero.karigar}</p>
        </div>
        <Touchstone copy={c.stone} />
      </section>

      {/* today vs with */}
      <section className="border-y border-paper-line bg-paper-card">
        <div className="mx-auto max-w-6xl px-5 py-14">
          <h2 className="font-display text-[2rem] text-ink">{c.compare.title}</h2>
          <div className="mt-6 overflow-hidden rounded-2xl border border-paper-line bg-paper-card shadow-card">
            <div className="hidden grid-cols-[1fr_1.2fr_1.2fr] bg-paper-deep text-[15px] font-semibold text-kasauti-600 sm:grid">
              <span className="px-5 py-3.5" />
              <span className="px-5 py-3.5">{c.compare.today}</span>
              <span className="px-5 py-3.5 text-bahi-700">{c.compare.with}</span>
            </div>
            {c.compare.rows.map(([what, today, withIt]) => (
              <div key={what} className="grid gap-1 border-t border-paper-line px-4 py-4 first:border-t-0 sm:grid-cols-[1fr_1.2fr_1.2fr] sm:gap-0 sm:px-0 sm:py-0 sm:first:border-t">
                <span className="font-semibold text-ink sm:px-5 sm:py-4">{what}</span>
                <span className="text-kasauti-600 line-through decoration-kasauti-600/30 sm:px-5 sm:py-4 sm:no-underline">
                  <span className="sm:hidden">{c.compare.today}: </span>
                  {today}
                </span>
                <span className="flex items-start gap-2 text-ink sm:px-5 sm:py-4">
                  <Icon name="check" className="mt-1 h-4 w-4 shrink-0 text-pakka-600" />
                  {withIt}
                </span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* how: a real sequence, so it is numbered */}
      <section className="mx-auto max-w-6xl px-5 py-16" data-tour="landing-workflow">
        <h2 className="font-display text-[2rem] text-ink">{c.how.title}</h2>
        <ol className="mt-8 grid gap-x-8 gap-y-10 md:grid-cols-4">
          {c.how.steps.map(([title, body], i) => (
            <li key={title} className="relative">
              <div className="flex items-center gap-3">
                <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-kasauti-800 font-display text-lg text-sona-200">{i + 1}</span>
                {i < c.how.steps.length - 1 && <span aria-hidden className="hidden h-px flex-1 bg-paper-sand md:block" />}
              </div>
              <h3 className="mt-4 text-xl font-semibold text-ink">{title}</h3>
              <p className="mt-2 text-kasauti-600">{body}</p>
            </li>
          ))}
        </ol>
      </section>

      {/* two audiences */}
      <section className="border-y border-paper-line bg-paper-card">
        <div className="mx-auto max-w-6xl px-5 py-16">
          <h2 className="font-display text-[2rem] text-ink">{c.who.title}</h2>
          <div className="mt-8 grid gap-6 md:grid-cols-2">
            {[c.who.jeweller, c.who.karigar].map((side, i) => (
              <div key={side.title} className={`rounded-2xl border p-6 sm:p-8 ${i === 0 ? "border-paper-line bg-paper" : "border-kasauti-900 bg-kasauti-800 text-paper-card"}`}>
                <h3 className={`font-display text-2xl ${i === 0 ? "text-ink" : "text-sona-200"}`}>{side.title}</h3>
                <ul className="mt-5 flex flex-col gap-3.5">
                  {side.points.map((p) => (
                    <li key={p} className="flex gap-3">
                      <Icon name="check" className={`mt-1 h-5 w-5 shrink-0 ${i === 0 ? "text-bahi-700" : "text-sona-300"}`} />
                      <span className={i === 0 ? "text-ink" : "text-paper-card/90"}>{p}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* promises */}
      <section className="mx-auto max-w-6xl px-5 py-16">
        <h2 className="max-w-2xl font-display text-[2rem] text-ink">{c.promise.title}</h2>
        <dl className="mt-8 grid gap-x-10 gap-y-8 sm:grid-cols-2">
          {c.promise.items.map(([title, body]) => (
            <div key={title} className="border-l-[3px] border-sona-500 pl-5">
              <dt className="text-xl font-semibold text-ink">{title}</dt>
              <dd className="mt-1.5 text-kasauti-600">{body}</dd>
            </div>
          ))}
        </dl>
      </section>

      {/* closing */}
      <section className="px-5 pb-16">
        <div className="mx-auto flex max-w-6xl flex-col items-start gap-6 rounded-3xl bg-bahi-700 px-6 py-10 text-white sm:px-10 md:flex-row md:items-center md:justify-between">
          <div className="max-w-xl">
            <h2 className="font-display text-[2rem] leading-tight text-white">{c.cta.title}</h2>
            <p className="mt-2 text-white/85">{c.cta.body}</p>
          </div>
          <div className="flex flex-wrap gap-3">
            <Link href="/signup" className="btn-sona min-h-[52px] px-6 text-lg">
              {c.cta.register}
            </Link>
            <Link href="/login" className="inline-flex min-h-[52px] items-center rounded-xl border border-white/40 px-6 text-lg font-semibold text-white hover:bg-white/10">
              {c.cta.login}
            </Link>
          </div>
        </div>
      </section>

      <footer className="border-t border-paper-line">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-5 py-6 text-sm text-kasauti-600">
          <span className="flex items-center gap-2">
            <Mark className="h-6 w-6" />
            {c.foot}
          </span>
        </div>
      </footer>
    </div>
  );
}
