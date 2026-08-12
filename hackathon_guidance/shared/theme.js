// Shared deck theme for the Multi-AMC hackathon decks.
//
// This replaces a require() of a theme file that lived under one author's
// OneDrive profile, which meant the VS Code deck could only be built on that
// one machine. The palette and fonts below reproduce the values the deck was
// authored against and align with the colours already inlined in
// tools/build_hackathon_deck.js.

const C = {
  // Core neutrals
  white: "FFFFFF",
  offWhite: "F7FAFC",
  light: "EDF3F7",
  lightGray: "D6E2EA",
  gray: "6B7C8C",
  charcoal: "102A43",

  // Brand blues
  navy: "16324F",
  darkBlue: "1B4F72",

  // Accents
  teal: "00A6A6",
  aqua: "73D2DE",
  mint: "B8E3D5",
  accent: "D9A441",
  red: "C0392B",

  // Microsoft Fabric greens
  fabric: "107C41",
  fabricDk: "0B5228",
  fabricLt: "C8E6D0",
};

const FONT = {
  heading: "Trebuchet MS",
  body: "Aptos",
};

function cardShadow() {
  return {
    type: "outer",
    blur: 12,
    offset: 2,
    angle: 90,
    color: "0B2239",
    opacity: 0.18,
  };
}

function subtleShadow() {
  return {
    type: "outer",
    blur: 6,
    offset: 1,
    angle: 90,
    color: "0B2239",
    opacity: 0.1,
  };
}

module.exports = { C, FONT, cardShadow, subtleShadow };
