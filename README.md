# Csillagrév – A lámpagyújtó

Rövid, böngészőben futó harmadik személyű mászós-felfedezős játék egy fiktív
közép-európai mezővárosban. Blender + Unity képességdemó: minden modell, textúra
és hang kódból készült, külső asset nélkül.

**Kipróbálható böngészőben:** https://huser123.github.io/Csillaggyujto-Unity-Blender/

## A játék

Csillagrévben minden alkonyatkor a lámpagyújtó gyújtja meg a háztetők
jelzőlámpásait, majd a toronyban megkongatja az esti harangot – addig a város
nem gyújt fényt. A régi lámpagyújtó eltűnt, ma este a játékos mászik a tetőkre.

1. **Láng** – a kovácsműhelyben (bemehető) a kohónál meggyújtod a lámpásodat.
2. **Hat tetőlámpás** – a városháza gerince, a fogadó tetőterasza, a pékség
   kéménye, a négyemeletes ház gerince, a malom (a folyón túl) és a városkapu
   teteje. Ahogy egyre több ég, ereszkedik a nap.
3. **Esti harang** – a harangtoronyban (bemehető, belső csigalépcső) kongatod meg;
   beesteledik, kigyulladnak az ablakok és a csillagok.

Mellékes: 8 csillagszilánk nehezen elérhető helyeken, kilátópont a torony
kupoláján (körpanoráma, utána a szilánkok is látszanak), szénásszekerek
„hit ugrásához”. Végigjátszás kb. 5–10 perc.

### Irányítás

| Billentyű | Funkció |
|---|---|
| WASD / nyilak | mozgás |
| egér | nézelődés (kattintásra zárolódik; jobb gombos húzással is megy) |
| Shift | futás – falnak futva felszalad és megkapaszkodik |
| Space | ugrás; mászás közben lendülés felfelé, A/D-vel oldalra |
| S + Space | hátraszaltó a falról |
| C / Ctrl | elengedés |
| E | interakció (kohó, lámpás, harang, kilátópont) |
| görgő | kamera távolsága |
| Esc / P | szünet, R újrakezdés |

Kontrollerrel is játszható (bal kar, jobb kar, A ugrás, X interakció, B elengedés).

## Mappák

```
Blender/
  scripts/common.py          anyagok, geometriaépítő, FBX-export
  scripts/build_town.py      a város (épületek, belső terek, terep, jelölők)
  scripts/build_character.py a lámpagyújtó figurája (tagolt, ízületenként)
  Csillagrev_Varos.blend     generált, szerkeszthető forrás
  Lampagyujto.blend
Unity/                       Unity 6.6 (6000.6.11f1) projekt, URP
  Assets/Csillagrev/
    Scripts/                 játéklogika (C#)
    Editor/                  import-beállítások és a jelenetépítő
    Models/                  a Blenderből exportált FBX-ek + materials.json
    Textures/ Audio/ Fonts/ Materials/ Shaders/ Scenes/
  Assets/WebGLTemplates/Csillagrev/   betöltőoldal
WebGL/                       kész, böngészőben futó build
Eszkozok/
  textures.py                csempézhető textúrák + normal mapek (numpy)
  hangok.py                  hangeffektek és zene szintézise (numpy)
  szerver.py                 statikus kiszolgáló a WebGL-buildhez
```

## Futtatás

A kész játék a `WebGL/` mappában van; fájlból (file://) nem indul, kiszolgáló kell:

```
python3 Eszkozok/szerver.py 8080
```

majd böngészőben: `http://localhost:8080/`. Asztali Chrome, Firefox vagy Edge
ajánlott (WebGL 2).

A GitHub Pages-változatot a `.github/workflows/pages.yml` teszi közzé a `WebGL/`
mappából minden olyan pushnál, amely a buildet módosítja. (A Pages nem küld
`Content-Encoding` fejlécet; ilyenkor a Unity-betöltő maga bontja ki a gzip-fájlokat.)

## Újraépítés a forrásból

Szükséges: Blender 5.x, Unity 6000.6.11f1 WebGL-modullal, Python 3 + numpy + Pillow.

```
# 1. textúrák és hangok
python3 Eszkozok/textures.py Unity/Assets/Csillagrev/Textures
python3 Eszkozok/hangok.py   Unity/Assets/Csillagrev/Audio
# 2. modellek (Blender háttérmódban)
blender -b --python Blender/scripts/build_town.py
blender -b --python Blender/scripts/build_character.py
# 3. Unity: anyagok, jelenet, WebGL-build (batch mód)
Unity -batchmode -projectPath Unity -buildTarget WebGL \
      -executeMethod Csillagrev.EditorTools.CsillagrevBuilder.BatchAll -logFile build.log
```

A szerkesztőben ugyanez a **Csillagrév** menüből érhető el. A jelenetet a
Blender-objektumok nevei vezérlik:

| Utótag / előtag | Jelentés a Unityben |
|---|---|
| `_Walls` | ütköző + `Climbable` réteg (mászható külső fal) |
| `_Roof`, `_Solid` | ütköző (járható, nem mászható) |
| `_NC` | csak látvány, nincs ütköző |
| `_INV` | láthatatlan ütköző (lépcsőrámpák, pályahatár) |
| `_Hay` | szénakazal (puha érkezés) |
| `_Spin` | forgó alkatrész (malomkerék) |
| `MK_*` | játékjelölő: lámpás, szilánk, kohó, harang, kilátópont, kezdőpont |

## Tesztparancsok

A böngésző konzoljából a játék vezérelhető (gyors bemutatáshoz, automatizált
teszthez):

```js
unityInstance.SendMessage("Jatek", "DebugCommand", "start");        // kezdés
unityInstance.SendMessage("Jatek", "DebugCommand", "lightall");     // láng + mind a 6 lámpás
unityInstance.SendMessage("Jatek", "DebugCommand", "tp 0 20 22.6 0"); // teleport a haranghoz
unityInstance.SendMessage("Jatek", "DebugCommand", "allapot");      // állapot a konzolra
```

`teszt`: rögzített 1/30 s szimulációs lépés és olcsó kép (szoftveres WebGL-hez).

## Technikai jegyzetek

- **Mászás**: a `Climbable` rétegű falakon több sugárvetéssel követi a fal
  normálisát; oldalazás, külső és belső sarok, felhúzódás a fal tetejére vagy
  párkány fölé, átvetődés alacsony akadályon, falról elrugaszkodás.
- **Animáció**: a figura merev testrészekből áll (Blender), a mozgást a
  `PlayerAnimator` procedurálisan számolja – nincs csontváz és nincs kulcskocka.
- **Fények**: alkonyi irányfény + procedurális égbolt, köd; a meggyújtott
  lámpások pontfényt kapnak; utófeldolgozás (bloom, ACES, vignetta), SSAO.
- **Betűkészletek**: Noto Serif és Inter (SIL Open Font License 1.1, a licenc a
  `Fonts/` mappában).
