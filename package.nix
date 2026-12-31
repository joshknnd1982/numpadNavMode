# Numpad Nav Mode for Linda, the screen reader of Sona Linux (NixOS), which is
# NVDA's own source brought to Linux.
#
#   share/linda/addons/numpadNavMode   the add-on, as Linda wants it
#   bin/numpad-nav-mode-linda-setup    puts it into the add-ons of the person
#                                      who runs it, updates it, or takes it out
#
#   pkgs.callPackage ./package.nix { }
{
  lib,
  stdenvNoCC,
  copyDesktopItems,
  desktop-file-utils,
  gettext,
  gobject-introspection,
  gtk3,
  makeDesktopItem,
  python3,
  scons,
  wrapGAppsHook3,
}:

let
  version = lib.head (
    builtins.match ".*addon_version=\"([0-9.]+)\".*" (
      lib.replaceStrings [ "\n" ] [ " " ] (builtins.readFile ./buildVars.py)
    )
  );
in
stdenvNoCC.mkDerivation {
  pname = "numpad-nav-mode-linda";
  inherit version;

  src = lib.fileset.toSource {
    root = ./.;
    fileset = lib.fileset.unions [
      ./COPYING.txt
      ./addon
      ./buildVars.py
      ./linux
      ./manifest-translated.ini.tpl
      ./manifest.ini.tpl
      ./readme.md
      ./sconstruct
      ./site_scons
      ./style.css
    ];
  };

  strictDeps = true;
  nativeBuildInputs = [
    copyDesktopItems
    desktop-file-utils
    gettext
    gobject-introspection
    python3
    scons
    wrapGAppsHook3
  ];
  buildInputs = [
    gtk3
    (python3.withPackages (packages: [ packages.pygobject3 ]))
  ];

  dontConfigure = true;

  # The add-on's own build, as for Windows: translations, guides and manifest.
  # Before it, the messages that have no translation of the authors get ours.
  buildPhase = ''
    runHook preBuild
    python3 linux/fill_translations.py linux/translations.txt addon/locale
    # An archive cannot hold the dates of the Nix store, which are before 1980.
    find . -exec touch -d @$SOURCE_DATE_EPOCH {} +
    PYTHONPATH=${python3.pkgs.makePythonPath [ python3.pkgs.markdown ]} scons
    runHook postBuild
  '';

  desktopItems = [
    (makeDesktopItem {
      name = "numpad-nav-mode-linda-setup";
      desktopName = "Add Numpad Nav Mode to Linda";
      comment = "Puts the add-on Numpad Nav Mode into the screen reader Linda, or updates it";
      exec = "numpad-nav-mode-linda-setup --window";
      icon = "preferences-desktop-accessibility";
      categories = [
        "Utility"
        "Accessibility"
      ];
    })
  ];

  facts = builtins.toJSON {
    addon = "numpadNavMode";
    title = "Numpad Nav Mode";
    command = "numpad-nav-mode-linda-setup";
    inherit version;
    source = "@out@/share/linda/addons/numpadNavMode";
    after = "Then turn Num Lock off and press Alt+Linda+Numpad Plus. The numpad is now Home, End, Page Up, Page Down and the arrows. The same keys switch it back.";
    kept = "Its settings stay in Linda's settings.";
  };
  passAsFile = [ "facts" ];

  installPhase = ''
    runHook preInstall
    mkdir -p $out/bin $out/share/linda/addons $out/share/linda/setup $out/share/doc/numpad-nav-mode
    python3 linux/make_addon.py numpadNavMode-${version}.nvda-addon $out/share/linda/addons/numpadNavMode
    substitute "$factsPath" $out/share/linda/setup/numpad-nav-mode.json --subst-var out
    substitute linux/linda_setup.py $out/bin/numpad-nav-mode-linda-setup \
      --replace-fail '@facts@' "$out/share/linda/setup/numpad-nav-mode.json"
    chmod 755 $out/bin/numpad-nav-mode-linda-setup
    cp COPYING.txt linux/README.md $out/share/doc/numpad-nav-mode/
    runHook postInstall
  '';

  doInstallCheck = true;
  installCheckPhase = ''
    runHook preInstallCheck
    python3 linux/tests/test_setup.py $out numpad-nav-mode-linda-setup
    desktop-file-validate $out/share/applications/*.desktop
    runHook postInstallCheck
  '';

  meta = {
    description = "Add-on for the screen reader Linda: the numpad as Home, End, Page Up, Page Down and arrows, for keyboards without those keys";
    longDescription = ''
      Linda, like NVDA, uses the numpad to read and to move. Press
      Alt+Linda+Numpad Plus, with Num Lock off, and the numpad works as it does
      without a screen reader: Home, End, Page Up, Page Down and the arrows, also
      with Shift, Control and the Linda key. The same keys switch it back. It can
      also start that way, and turn Num Lock on or off when Linda starts. It
      speaks all of Linda's languages; fifty of them are an AI's translations
      that no native speaker has checked.

      Numpad Nav Mode was written for NVDA by Luke Davis (Open Source Systems,
      Ltd.) and is maintained by Luke Davis and Joseph Lee. Josh Kennedy brought it to Linda.
      The command numpad-nav-mode-linda-setup, or the menu entry "Add Numpad Nav
      Mode to Linda", puts it into the add-ons of the person who runs it.
    '';
    homepage = "https://github.com/joshknnd1982/numpadNavMode";
    changelog = "https://github.com/joshknnd1982/numpadNavMode/blob/master/changes.md";
    license = lib.licenses.gpl2Plus;
    platforms = [ "x86_64-linux" ];
    mainProgram = "numpad-nav-mode-linda-setup";
  };
}
