"""Reviewed differences, ungraded records and unresolved identities in the rebuild baseline."""

# Records the rebuild has no command for, by name prefix. A model that gains one removes its line and is graded.
UNGRADED = {
    "query.pact": "the rebuild takes the protocol ID from advertisements only",
    "dreamview.query.": "the rebuild's DreamView reads are not mapped",
    "dreamview.member_": "the rebuild numbers DreamView members from the lamp itself, master from its first member",
    "dreamview.video_settings": "the rebuild names DreamView sample areas and contents, master numbers them",
    "dreamview.delete_group": "the rebuild has no DreamView group deletion",
}
# Cases the rebuild's model does not yet reproduce, as (sku, label prefix, name prefix, kind, reason). Remove one when
# fixed: each is strict, so a fixed case fails until its line is gone. The kind is the difference the reason predicts:
# "differs" (other bytes), "refused" (master sent it) or "extra" (master refused or never granted it).
PACT_1_1_NO_SOUND = (
    "master's 1/1 profile has no video sound effects, so master refuses them; the rebuild grants them to 1/1 from "
    "firmware 1.06.01 on hardware 1.x and 1.07.02 on hardware 3.x"
)
PACT_1_1_NO_WHITE_BALANCE = (
    "master's 1/1 profile exposes no video white balance; the rebuild grants it by version on any protocol ID"
)
UNLISTED_DREAMVIEW = (
    "master grants DreamView only on 1/1, 2/1, 3/1 and 4/1; the rebuild treats an unlisted protocol ID like its newest "
    "and keeps DreamView"
)
SEGMENT_PAGE_LIMIT = (
    "master offers four segment pages on 3/1 hardware 3.x, which answers four records per page; the rebuild's query "
    "accepts any page number"
)
CHIP_3_SCENE_FORMAT_1 = (
    "master withheld format-1 scenes below firmware 1.06.00; a real H618A on 3/1 hardware 3.08.01, firmware 1.00.11 "
    "accepted and reported format-1 scenes, so 3/1 hardware 3.x gets format 1"
)
SCENE_FORMAT_AT_HARDWARE_1_00_03 = (
    "master offered scene format 1 from hardware 1.00.02; for this product type the reference needs 1.00.03, and the "
    "rebuild follows it (decided 2026-12-07)"
)
SCENE_FORMAT_REQUIRES_QUALIFIED_VERSIONS = (
    "master converted format-1 scenes below firmware 1.06.00 or hardware 1.00.02 through an unreachable path; the "
    "live reference screen withholds format 1 there, and the rebuild follows it"
)
SCENE_AS_CATALOGUED = (
    "master fitted a layered scene to the light count and folded its layer options on older lamps; the reference sends "
    "a catalogue scene as the catalogue gives it, at the speed chosen, and the rebuild follows it (decided 2026-12-07)"
)
INITIALISED_LAYERED_BACKGROUND = (
    "H617A's 501 template now follows the reference's initialised blue background and rainbow split, matching H618A; "
    "master emitted the previous uninitialised green seed"
)
SECTIONS_WITH_LEVELS = (
    "master read older section pages colour only, four per page, from an unrouted screen; the live reference screen "
    "reads brightness and colour three per page on every identity, and the rebuild follows it (decided 2026-12-07)"
)
UNLISTED_PROTOCOL = "master narrows an unlisted protocol ID; the rebuild treats it as the newest listed ID"
H6046_NO_PROTOCOL = (
    "master withholds these actions without an advertised protocol ID; the rebuild retains the reference's "
    "product-type controls when no protocol ID is advertised"
)
H6046_BAR_KELVIN = (
    "master writes only the selected section; the reference expands a colour-temperature selection to every section "
    "of each selected bar"
)
H70C2_SECTIONS = (
    "master used 15 segments and five 3-record pages; the reachable H70C2 screen has 10 sections read four per page "
    "(4+4+2), which the rebuild follows"
)
H70C2_MUSIC = (
    "master's H70C2 records use older defaults for the remaining companion modes; the reachable RGBIC screen scales "
    "Piano Keys and Day and Night to the 200 physical lights"
)
# Records whose bytes follow the live unified RGBIC reference screen rather than master's unrouted defaults.
_SELECT_MUSIC = "3301010000000000000000000000000000000033"
LIVE_SCREEN_COLOUR_MODE_SELECTOR = (
    "master queried colour mode with selector 0 from an unrouted screen; the live reference screen sends selector 1"
)
_SHINY_REFERENCE = [
    _SELECT_MUSIC,
    "a3000102413107ff0000ff7f00ffff0000ff0057",
    "a3ff0000ff00ffff8b00ff05640a0000000000bc",
    "3305133163000000000000000000000000000077",
]
_DAY_AND_NIGHT_7_20 = [
    _SELECT_MUSIC,
    "a3000102413707ff0000ff7f00ffff0000ff0051",
    "a3ff0000ff00ffff8b00ff0714000000000000c4",
    "3305133763000000000000000000000000000071",
]
_DAY_AND_NIGHT_10_20 = [
    _SELECT_MUSIC,
    "a3000102413707ff0000ff7f00ffff0000ff0051",
    "a3ff0000ff00ffff8b00ff0a14000000000000c9",
    "3305133763000000000000000000000000000071",
]
_SEPARATION_SHORT = [
    _SELECT_MUSIC,
    "a3000102413207ff0000ff7f00ffff0000ff0054",
    "a3ff0000ff00ffff8b00ff0300610000000000b5",
    "3305133263000000000000000000000000000074",
]
_FOUNTAIN_IC1 = [
    _SELECT_MUSIC,
    "a3000102413507ff0000ff7f00ffff0000ff0053",
    "a3ff0000ff00ffff8b00ff010101500000000086",
    "3305133563000000000000000000000000000073",
]
_PIANO_KEYS_30 = [
    _SELECT_MUSIC,
    "a3000102413407ff0000ff7f00ffff0000ff0052",
    "a3ff0000ff00ffff8b00ff000f0a0107000000d4",
    "3305133463000000000000000000000000000072",
]
_PIANO_KEYS_200 = [
    _SELECT_MUSIC,
    "a3000102413407ff0000ff7f00ffff0000ff0052",
    "a3ff0000ff00ffff8b00ff003c23011e000000d7",
    "3305133463000000000000000000000000000072",
]
_DAY_AND_NIGHT_28_20 = [
    _SELECT_MUSIC,
    "a3000102413707ff0000ff7f00ffff0000ff0051",
    "a3ff0000ff00ffff8b00ff1c14000000000000df",
    "3305133763000000000000000000000000000071",
]
REFERENCE_FRAMES = {
    ("H612A", "music.day_and_night"): _DAY_AND_NIGHT_10_20,
    ("H612A", "music.fountain"): [
        _SELECT_MUSIC,
        "a3000102413507ff0000ff7f00ffff0000ff0053",
        "a3ff0000ff00ffff8b00ff010105500000000082",
        "3305133563000000000000000000000000000073",
    ],
    ("H612A", "music.hopping"): [
        _SELECT_MUSIC,
        "a3000103413307ff0000ff7f00ffff0000ff0054",
        "a3010000ff00ffff8b00ff010101196201030352",
        "a3ff080000000000000000000000000000000054",
        "3305133363000000000000000000000000000075",
    ],
    ("H612A", "music.separation"): _SEPARATION_SHORT,
    ("H612A", "music.shiny"): _SHINY_REFERENCE,
    ("H612A", "geometry.ic1.music.fountain"): _FOUNTAIN_IC1,
    ("H612A", "geometry.ic1.music.hopping"): [
        _SELECT_MUSIC,
        "a3000103413307ff0000ff7f00ffff0000ff0054",
        "a3010000ff00ffff8b00ff010101196201030150",
        "a3ff01000000000000000000000000000000005d",
        "3305133363000000000000000000000000000075",
    ],
    ("H612A", "geometry.ic1.music.separation"): _SEPARATION_SHORT,
    ("H612A", "geometry.ic1.music.shiny"): _SHINY_REFERENCE,
    ("H617A", "music.separation"): _SEPARATION_SHORT,
    ("H617A", "music.hopping"): [
        _SELECT_MUSIC,
        "a3000103413307ff0000ff7f00ffff0000ff0054",
        "a3010000ff00ffff8b00ff010101196201030253",
        "a3ff06000000000000000000000000000000005a",
        "3305133363000000000000000000000000000075",
    ],
    ("H617A", "music.piano_keys"): [
        _SELECT_MUSIC,
        "a3000102413407ff0000ff7f00ffff0000ff0052",
        "a3ff0000ff00ffff8b00ff000b0a0405000000d7",
        "3305133463000000000000000000000000000072",
    ],
    ("H617A", "music.fountain"): [
        _SELECT_MUSIC,
        "a3000102413507ff0000ff7f00ffff0000ff0053",
        "a3ff0000ff00ffff8b00ff010103500000000084",
        "3305133563000000000000000000000000000073",
    ],
    ("H617A", "music.day_and_night"): _DAY_AND_NIGHT_7_20,
    ("H617A", "music.shiny"): _SHINY_REFERENCE,
    ("H617C", "music.day_and_night"): _DAY_AND_NIGHT_7_20,
    ("H617E", "music.hopping"): [
        _SELECT_MUSIC,
        "a3000103413307ff0000ff7f00ffff0000ff0054",
        "a3010000ff00ffff8b00ff010101196201030455",
        "a3ff0c0000000000000000000000000000000050",
        "3305133363000000000000000000000000000075",
    ],
    ("H617E", "music.piano_keys"): _PIANO_KEYS_30,
    ("H617E", "music.separation"): [
        _SELECT_MUSIC,
        "a3000102413207ff0000ff7f00ffff0000ff0054",
        "a3ff0000ff00ffff8b00ff0300630000000000b7",
        "3305133263000000000000000000000000000074",
    ],
    ("H617E", "music.fountain"): [
        _SELECT_MUSIC,
        "a3000102413507ff0000ff7f00ffff0000ff0053",
        "a3ff0000ff00ffff8b00ff010203550000000082",
        "3305133563000000000000000000000000000073",
    ],
    ("H617E", "music.day_and_night"): _DAY_AND_NIGHT_7_20,
    ("H617E", "music.shiny"): _SHINY_REFERENCE,
    ("H617F", "music.hopping"): [
        _SELECT_MUSIC,
        "a3000103413307ff0000ff7f00ffff0000ff0054",
        "a3010000ff00ffff8b00ff010101196201030657",
        "a3ff12000000000000000000000000000000004e",
        "3305133363000000000000000000000000000075",
    ],
    ("H617F", "music.separation"): [
        _SELECT_MUSIC,
        "a3000102413207ff0000ff7f00ffff0000ff0054",
        "a3ff0000ff00ffff8b00ff0300630000000000b7",
        "3305133263000000000000000000000000000074",
    ],
    ("H617F", "music.fountain"): [
        _SELECT_MUSIC,
        "a3000102413507ff0000ff7f00ffff0000ff0053",
        "a3ff0000ff00ffff8b00ff010205550000000084",
        "3305133563000000000000000000000000000073",
    ],
    ("H617F", "music.shiny"): _SHINY_REFERENCE,
    ("H618A", "music.day_and_night"): _DAY_AND_NIGHT_7_20,
    ("H619A", "music.day_and_night"): _DAY_AND_NIGHT_10_20,
    ("H61E5", "music.day_and_night"): _DAY_AND_NIGHT_7_20,
    ("H61E5", "music.piano_keys"): [
        _SELECT_MUSIC,
        "a3000102413407ff0000ff7f00ffff0000ff0052",
        "a3ff0000ff00ffff8b00ff000f230107000000fd",
        "3305133463000000000000000000000000000072",
    ],
    ("H61E5", "geometry.ic30.music.day_and_night"): _DAY_AND_NIGHT_7_20,
    ("H61E5", "geometry.ic30.music.piano_keys"): _PIANO_KEYS_30,
    ("H61E5", "geometry.ic1.music.day_and_night"): [
        _SELECT_MUSIC,
        "a3000102413707ff0000ff7f00ffff0000ff0051",
        "a3ff0000ff00ffff8b00ff0114000000000000c2",
        "3305133763000000000000000000000000000071",
    ],
    ("H61E5", "geometry.ic1.music.fountain"): _FOUNTAIN_IC1,
    ("H70C2", "music.piano_keys"): _PIANO_KEYS_200,
    ("H70C2", "music.day_and_night"): _DAY_AND_NIGHT_28_20,
}
DAY_AND_NIGHT_MIN_PIECE = (
    "master refused day_and_night at one light because lights // 2 produced zero; the rebuild clamps piece_count to at "
    "least one"
)
PRODUCT_TYPE_SETTINGS = (
    "master gave the panel/ring switches and power-on behaviour only to the owner-qualified H60A6; the reference "
    "gives them to the product type whatever the identity, and the rebuild follows it (decided 2026-12-07)"
)
DIY_DESTINATION_FROM_ONE = (
    "master accepted destination 0, while the reference allocates saved DIY effects at destinations 1 through 240"
)
H60A1_STANDARD_MODE_QUERY = (
    "master sent a bulk AC03 status query from another model's path; the live reference screen for H60A1 uses "
    "standalone AA0501 colour-mode reads with no bulk status"
)
H6020_LIVE_KELVIN_RANGE = (
    "master clamped colour temperature to 2200..6500 from an unrouted helper; the live reference screen clamps "
    "product type 210 to 2700..6500"
)
H6020_VERSION_READS = (
    "master omitted firmware and hardware queries from H6020's read domains; the reference reads both on setup and "
    "the rebuild reads them on every connection"
)
PAINT_TEMPLATE_BLACK_BACKGROUND = (
    "master's H6076 paint template hardcoded a white background; the rebuild's generic paint template omits background "
    "and compiles to black while PHYSICAL_IC_PAINT supplies white in Studio"
)
H6076_KELVIN_WITHOUT_PROTOCOL_ID = (
    "master gave 2700..6500 K unless protocol ID was 1/1; the reference gives 2200..6500 K whenever protocol type is "
    "not 2, including when no protocol ID is advertised"
)
H6076_COMBINED_STATUS = (
    "master used standalone status queries on protocol 2/1; the reachable reference screen requests domains A5 and A3 "
    "together. Base records are parsed only if present, and hardware responses remain unverified"
)
H7020_KELVIN = "The reference writes black direct RGB alongside the Kelvin companion and permits 2000..9000 K."
H7020_STOCK_GEOMETRY = (
    "The reference uploads catalogue layers without fitting them to the configured strings. "
    "Master refuses an unqualified count and refits layers at the qualified count."
)
H7020_SAVED_SPIN = "The reference starts saved Spin through scene 508; master starts it through the DIY slot."
H6179_LOCAL_SCENES = (
    "The reference's reachable local scene list contains only codes 4, 5, 7, 8, 9, 10 and 16; "
    "master's sampled catalogue scenes are not in that list."
)
H6179_PALETTE_ROUTE = (
    "The reference's product-type check always selects the FE-prefixed A1 normal-editor palette upload; "
    "master used A3 for the unlisted protocol 10/1 and withheld DIY without an ID."
)
H6179_CURRENT_LIMIT = (
    "The reference grants the current-limit switch to product type 12 without an identity check; "
    "master withheld it without protocol 1/1."
)
H6053_PAIRED_STATUS = (
    "master queried a segment page below the positive firmware 1.00.12 and hardware 1.00.00 threshold; "
    "the reference reads both paired colours from colour mode there, without segment pages"
)
H6053_BAR_KELVIN = (
    "master addressed only the first section; the reference expands any selected section's Kelvin write to "
    "all six sections of its bar, and the rebuild follows it"
)
H6053_PALETTE_DESTINATION = (
    "master's normal palette template starts destination 254; the reference allocates normal DIY destinations "
    "1 through 240, and FE is an upload prefix rather than an activation destination"
)
H6053_BRIGHTNESS_WITHOUT_PROTOCOL_ID = (
    "master refused brightness without a protocol ID; the reference selects percent brightness unless the ID is "
    "1/1, and the rebuild's identity policy accepts an advertisement without an ID"
)
H6053_MUSIC_WITHOUT_PROTOCOL_ID = (
    "master withheld music without a protocol ID; the reference's music constructor selects the eight modern-coded "
    "modes when no registered ID matches, and the rebuild's identity policy accepts an advertisement without an ID"
)
H6053_SCENES_WITHOUT_PROTOCOL_ID = (
    "master withheld these uploaded scenes without a protocol ID; the reference grants scene formats by firmware "
    "1.01.00 independently of the ID, and the rebuild's identity policy accepts an advertisement without an ID"
)
_H6053_NO_ID = ("fw1.00.10-hw0.00.00", "fw1.00.12-hw1.00.00", "fw1.01.00-hw0.00.00")
H6117_OLD_SCREEN = (
    "master selected an RGBIC controller by protocol ID alone; the reference selects the old RGB screen below "
    "hardware 1.00.02, with music selector 01 and codes 0/3/1/2"
)
H6117_EARLY_MUSIC = (
    "master reversed Spectrum and Rolling on the early RGBIC controller; the reference assigns them codes 18 and 19"
)
H6117_KELVIN = (
    "master withheld Kelvin on 1/1 and always used selector 15 on 2/1; the reference offers 2000..9000 K on both "
    "screens, choosing flagged 02, masked 0b or 15 from hardware and firmware, independently of protocol ID"
)
H6117_GRADUAL = (
    "master granted gradual switching from another model's settings; neither reached H6117 settings screen admits it"
)
H6117_NORMAL_TEMPLATES = (
    "master offered generic layered template 501; the reached normal editor offers thirteen variants 20..32, "
    "started through scene 2002, not that template"
)
H6117_PALETTE_DESTINATION = (
    "master replaced the requested destination 0 with its old-controller default FE; the reference normal editor "
    "selects its supplied DIY destination independently of the FE-prefixed A1 upload"
)
H6117_PAINT_DESTINATION = (
    "master replaced the requested destination 0 with the paint default 800; the rebuild keeps the supplied "
    "destination and uses 800 only when no destination is supplied"
)
H6117_PART_BRIGHTNESS = (
    "master granted paint and part brightness by protocol ID alone; the reached RGBIC screen requires hardware "
    "1.00.02 before either is admitted, even on 2/1"
)
H6117_EXPANDED_MUSIC = (
    "master granted companion music at firmware 1.07 on hardware 1.00.00; the reference's early RGBIC screen "
    "requires hardware 1.00.02 as well as firmware 1.07"
)
H6117_UNLISTED_CONTROLLER = (
    "master refused an unlisted protocol or hardware controller; the reference chooses its screen by hardware "
    "and the rebuild resolves an unlisted protocol to its newest listed controller"
)
H6117_A1_LABELS = (
    "pact1.1-fw1.02.02-hw1.00.01",
    "pact1.1-fw1.02.03-hw1.00.01",
    "pact1.1-fw1.03.17-hw1.00.01",
    "pact1.1-fw1.03.18-hw1.00.01",
    "pact1.1-fw1.03.18-hw1.00.02",
    "pact1.1-fw1.03.99-hw1.00.02",
    "pact1.1-fw1.04.00-hw1.00.02",
    "pact1.1-fw1.05.99-hw1.00.02",
    "pact1.1-fw1.06.00-hw1.00.01",
    "pact1.1-fw1.06.00-hw1.00.02",
    "pact1.1-fw1.06.99-hw1.00.02",
    "pact1.1-fw1.07.00-hw1.00.00",
    "pact1.1-fw1.07.00-hw1.00.02",
)
H6117_UNLISTED_LABELS = (
    "pact0.1-fw1.06.00-hw1.00.02",
    "pact1.0-fw1.06.00-hw1.00.02",
    "pact1.1-fw1.06.00-hw2.01.00",
    "pact1.1-fw2.04.00-hw1.00.00",
    "pact1.1-fw2.04.00-hw2.01.00",
    "pact2.1-fw4.01.00-hw4.00.00",
)
H6117_UNLISTED_SECTIONED_LABELS = (
    "pact0.1-fw1.06.00-hw1.00.02",
    "pact1.0-fw1.06.00-hw1.00.02",
    "pact1.1-fw1.06.00-hw2.01.00",
    "pact1.1-fw2.04.00-hw2.01.00",
    "pact2.1-fw4.01.00-hw4.00.00",
)
H6117_REFERENCE_DIFFERENCES = (
    (
        (*H6117_A1_LABELS, "pact2.1-fw1.", "pact2.1-fw2.", "pact2.1-fw3."),
        ("boolean.gradual.",),
        "refused",
        H6117_GRADUAL,
    ),
    (H6117_A1_LABELS, ("effect.single-layer.template:single:0:0",), "differs", H6117_PALETTE_DESTINATION),
    (
        (
            "pact1.1-fw1.02.02-hw1.00.01",
            "pact1.1-fw1.02.03-hw1.00.01",
            "pact1.1-fw1.03.17-hw1.00.01",
            "pact1.1-fw1.03.18-hw1.00.01",
            "pact1.1-fw1.06.00-hw1.00.01",
            "pact1.1-fw1.07.00-hw1.00.00",
            "pact2.1-fw1.03.17-hw1.00.01",
            "pact2.1-fw1.03.18-hw1.00.01",
        ),
        ("music.energetic", "music.rhythm", "music.rolling", "music.spectrum", "effect.music.template:music:energetic"),
        "differs",
        H6117_OLD_SCREEN,
    ),
    (
        (
            "pact1.1-fw1.03.18-hw1.00.02",
            "pact1.1-fw1.03.99-hw1.00.02",
            "pact1.1-fw1.04.00-hw1.00.02",
            "pact1.1-fw1.05.99-hw1.00.02",
            "pact1.1-fw1.06.00-hw1.00.02",
            "pact1.1-fw1.06.99-hw1.00.02",
            "pact1.1-fw1.07.00-hw1.00.02",
        ),
        ("music.rolling", "music.spectrum"),
        "differs",
        H6117_EARLY_MUSIC,
    ),
    (
        (
            "pact1.1-fw1.04.00-hw1.00.02",
            "pact1.1-fw1.05.99-hw1.00.02",
            "pact1.1-fw1.06.00-hw1.00.02",
            "pact1.1-fw1.06.99-hw1.00.02",
            "pact1.1-fw1.07.00-hw1.00.02",
            "pact2.1-fw1.04.",
            "pact2.1-fw1.06.",
            "pact2.1-fw1.07.",
            "pact2.1-fw2.",
            "pact2.1-fw3.",
        ),
        ("effect.advanced.template:native-diy:501",),
        "refused",
        H6117_NORMAL_TEMPLATES,
    ),
    (
        ("pact1.1-fw1.06.00-hw1.00.02", "pact1.1-fw1.06.99-hw1.00.02", "pact1.1-fw1.07.00-hw1.00.02"),
        ("effect.single-layer.template:paint",),
        "differs",
        H6117_PAINT_DESTINATION,
    ),
    (
        ("pact2.1-fw1.03.17-hw1.00.01", "pact2.1-fw1.03.18-hw1.00.01"),
        ("effect.single-layer.template:paint",),
        "refused",
        H6117_PART_BRIGHTNESS,
    ),
    (
        ("pact2.1-fw1.03.18-hw1.00.01",),
        ("segment.brightness.",),
        "refused",
        H6117_PART_BRIGHTNESS,
    ),
    (
        ("pact1.1-fw1.07.00-hw1.00.00",),
        (
            "music.bloom",
            "music.day_and_night",
            "music.fountain",
            "music.hopping",
            "music.piano_keys",
            "music.separation",
            "music.shiny",
        ),
        "refused",
        H6117_EXPANDED_MUSIC,
    ),
    (
        ("pact1.1-fw1.02.02-hw1.00.01", "pact1.1-fw1.02.03-hw1.00.01", "pact1.1-fw1.03.17-hw1.00.01"),
        ("color_temp.",),
        "extra",
        H6117_KELVIN,
    ),
    (
        (
            *H6117_UNLISTED_LABELS,
            "pact1.1-fw1.03.18-hw1.00.01",
            "pact1.1-fw1.03.18-hw1.00.02",
            "pact1.1-fw1.03.99-hw1.00.02",
            "pact1.1-fw1.04.00-hw1.00.02",
            "pact1.1-fw1.05.99-hw1.00.02",
            "pact1.1-fw1.06.00-hw1.00.01",
            "pact1.1-fw1.07.00-hw1.00.00",
        ),
        ("color_temp.", "segment.color_temp."),
        "extra",
        H6117_KELVIN,
    ),
    (("pact2.1-fw1.03.17-hw1.00.01",), ("color_temp.",), "differs", H6117_KELVIN),
    (
        ("pact2.1-fw1.03.18-hw1.00.01", "pact2.1-fw1.04.00-hw1.00.02"),
        ("color_temp.", "segment.color_temp."),
        "differs",
        H6117_KELVIN,
    ),
    (
        H6117_UNLISTED_LABELS,
        (
            "brightness.1",
            "brightness.50",
            "query.brightness",
            "query.colour_mode",
            "rgb.",
            "scene.sunrise",
            "effect.music.template:music:energetic",
            "effect.single-layer.template:single:0:0",
            "music.energetic",
            "music.rhythm",
            "music.rolling",
            "music.spectrum",
            "segment.color.all",
            "segment.color.first",
            "segment.color.half",
            "segment.color.two_groups",
        ),
        "extra",
        H6117_UNLISTED_CONTROLLER,
    ),
    (
        H6117_UNLISTED_SECTIONED_LABELS,
        (
            "effect.single-layer.template:paint",
            "scene.awaken c",
            "scene.dracarys",
            "scene.green reign",
            "scene.halloween-a",
            "segment.brightness.",
        ),
        "extra",
        H6117_UNLISTED_CONTROLLER,
    ),
    (
        ("pact1.1-fw1.06.00-hw2.01.00", "pact1.1-fw2.04.00-hw2.01.00", "pact2.1-fw4.01.00-hw4.00.00"),
        ("brightness.0",),
        "extra",
        H6117_UNLISTED_CONTROLLER,
    ),
    (
        ("pact1.1-fw2.04.00-hw2.01.00",),
        (
            "music.bloom",
            "music.day_and_night",
            "music.fountain",
            "music.hopping",
            "music.piano_keys",
            "music.separation",
            "music.shiny",
        ),
        "extra",
        H6117_UNLISTED_CONTROLLER,
    ),
)
H6139_UNLISTED_CONTROLLER = (
    "Master used the original controller for 1/1 and 10/0. The reference rejects both parsed pairs at the editor "
    "gate; rebuild applies its experimental newest-listed (10/2) fallback, not an ordinary-editor wire rule."
)
H6139_ORIGINAL_CONTROLLER = (
    "Rebuild uses its no-ID controller when there is no qualified protocol ID; master "
    "refused a lamp without an ID unless its name or exact versions marked the original controller."
)
H6139_KELVIN_COMPANION = (
    "The reference's product type 39 slider writes the Kelvin companion RGB in the direct field too; "
    "master wrote white."
)
H6139_MUSIC_COMPANIONS = (
    "The reference names companion mode 0x31 shiny, not radiant, and defaults bloom and shiny to its seven-colour "
    "music palette, which the rebuild sends; master sent one red colour."
)
H6159_PICKER_KELVIN = (
    "the reachable whole-colour picker repeats its temperature-table RGB in the direct and companion fields; "
    "master left the direct RGB field at its generic default"
)
H6159_CURRENT_ROUTE = (
    "the reachable protocol 2/1 route offers scene options and both inline music styles at every firmware; "
    "master applied the no-ID firmware 1.03.00 gate to it"
)
H6159_NO_ID = (
    "the reachable SKU route supports the no-ID lamp by its reported versions; master restricted an unqualified "
    "no-ID controller to power"
)
H6159_MUSIC_BODY = (
    "Bloom defaults to the seven-colour music palette; master uploaded one red entry with the same timing"
)
H6159_MUSIC_NAME = (
    "the reachable 0x31 preset is Shiny; master's Radiant name is a deferred legacy alias, not a second model mode"
)
KNOWN_FAILURES: tuple[tuple[str, str, str, str, str], ...] = (
    ("H6022", "unidentified", "rgb.", "differs", "Whole-lamp RGB uses selector 0x0d, not a 15-section mask."),
    ("H6022", "unidentified", "effect.single-layer.template:single:0:0", "refused", DIY_DESTINATION_FROM_ONE),
    *(
        (
            "H6022",
            "unidentified",
            name,
            "differs",
            "The matrix scene replaces the catalogue prefix with 0x5a before upload; master retained 0x41.",
        )
        for name in ("scene.halloween", "scene.sunrise")
    ),
    (
        "H6022",
        "unidentified",
        "color_temp.",
        "differs",
        "The Kelvin slider sends selector 0x0d with black direct RGB and a Kelvin companion, without a section mask.",
    ),
    (
        "H6022",
        "unidentified",
        "query.segments.",
        "refused",
        "The detail connection reads whole-lamp mode and adds no segment-page controllers.",
    ),
    *(
        (
            "H6022",
            "unidentified",
            name,
            "refused",
            "The ordinary colour editor has one piece and writes whole-lamp colour; master exposed 15 sections.",
        )
        for name in (
            "segment.brightness.",
            "segment.color.all",
            "segment.color.first",
            "segment.color.half",
            "segment.color.two_groups",
        )
    ),
    (
        "H60B2",
        "unidentified",
        "music.hopping",
        "differs",
        "The reference starts Hopping with base RGB 1,1,1; master sent black.",
    ),
    (
        "H60B2",
        "unidentified",
        "scene.macaron colors",
        "differs",
        "The reference uploads the current stock body unchanged; master recorded an older body for the same effect.",
    ),
    (
        "H66A0",
        "unidentified",
        "video.relative_brightness",
        "refused",
        "The recorded builder input lacks the current pair the reference retains after the four edge levels.",
    ),
    *(
        (
            "H66A0",
            "unidentified",
            f"{prefix}effect.single-layer.template:{template}",
            "refused",
            "The normal palette and paint editors use the saved destination or allocate 1 through 240. "
            "Master replaced the recorded destination zero with 254.",
        )
        for prefix in ("", "geometry.ic1.", "geometry.ic30.", "geometry.ic60.")
        for template in ("single:0:0", "paint")
    ),
    (
        "H66A0",
        "unidentified",
        "video.white_balance",
        "refused",
        "The reachable white-balance dialog offers calibration, not master's scalar position.",
    ),
    (
        "H66A0",
        "unidentified",
        "video.blank_screen.on",
        "differs",
        "Without a current policy the reference normalises the same-tone delay to 300 seconds; master used 120.",
    ),
    (
        "H66A0",
        "unidentified",
        "video.mode.",
        "refused",
        "Master recorded Boolean capture areas, not the four-style picture selection the reference takes.",
    ),
    *(
        (
            "H66A0",
            "unidentified",
            f"{prefix}effect.video.template:video:movie",
            "extra",
            "Master seeded scalar white balance and register defaults; switching movie mode retains those settings.",
        )
        for prefix in ("", "geometry.ic1.", "geometry.ic30.", "geometry.ic60.")
    ),
    *(
        (
            "H6099",
            "",
            f"music.{mode}",
            "differs",
            "Without a recorded count master skipped the companion upload; "
            "the reference uses the product's nominal 50 lights when the device-list count is absent.",
        )
        for mode in ("day_and_night", "fountain", "hopping", "piano_keys", "separation")
    ),
    *(
        (
            "H6099",
            "",
            f"{prefix}effect.single-layer.template:{template}",
            "refused",
            "The reference editor uses the saved destination or allocates one from 1 through 240; "
            "master replaced the recorded slot zero with 254.",
        )
        for prefix in ("", "geometry.ic29.", "geometry.ic30.", "geometry.ic60.")
        for template in ("single:0:0", "paint")
        if prefix or template != "paint"
    ),
    *(
        (
            "H6099",
            "",
            f"{prefix}effect.video.template:video:movie",
            "extra",
            "Master populated the movie template with a white-balance position and separate register defaults; "
            "the reference switches picture mode without changing those registers.",
        )
        for prefix in ("", "geometry.ic29.", "geometry.ic30.", "geometry.ic60.")
    ),
    *(
        ("H6159", label, "effect.single-layer.", "refused", DIY_DESTINATION_FROM_ONE)
        for label in ("original-controller-name-fw", "original-controller-versions-fw")
    ),
    *(
        (
            "H6159",
            "original-controller-name-fw1.00.10",
            key,
            "refused",
            "The original single music control has no named style; master exposed it under dynamic.",
        )
        for key in ("music.dynamic", "effect.music.template:music:dynamic")
    ),
    *(
        ("H6159", label, key, kind, reason)
        for label in ("original-controller-name-fw1.07", "original-controller-versions-fw1.07")
        for key, kind, reason in (
            ("music.bloom", "differs", H6159_MUSIC_BODY + "; the original controller starts it with 0x0e, not 0x13"),
            ("music.radiant", "refused", H6159_MUSIC_NAME),
        )
    ),
    *(
        (
            "H6159",
            "original-controller-name-pact1.none",
            key,
            "extra",
            "A type without a code does not select the later controller. The original SKU route still operates; "
            "master limited the incomplete pair to power.",
        )
        for key in (
            "brightness.1",
            "brightness.50",
            "query.brightness",
            "query.colour_mode",
            "color_temp.",
            "effect.music.",
            "music.bloom",
            "music.dynamic",
            "music.soft",
            "rgb.",
            "scene.",
        )
    ),
    ("H6159", "pact1.1", "brightness.1", "differs", UNLISTED_PROTOCOL),
    ("H6159", "pact1.1", "brightness.50", "differs", UNLISTED_PROTOCOL),
    ("H6159", "pact1.1", "brightness.0", "extra", UNLISTED_PROTOCOL),
    ("H6159", "pact1.1", "color_temp.", "differs", UNLISTED_PROTOCOL),
    ("H6159", "pact1.1", "rgb.", "differs", UNLISTED_PROTOCOL),
    ("H6159", "pact1.1", "music.dynamic", "differs", UNLISTED_PROTOCOL),
    ("H6159", "pact1.1", "effect.music.template:music:dynamic", "differs", UNLISTED_PROTOCOL),
    ("H6159", "pact1.1", "music.soft", "differs", UNLISTED_PROTOCOL),
    ("H6159", "pact1.1-fw1.02", "music.soft", "extra", H6159_CURRENT_ROUTE),
    ("H6159", "pact1.1-fw1.02", "scene.disco", "extra", H6159_CURRENT_ROUTE),
    ("H6159", "pact1.1-fw1.02", "scene.dusk", "extra", H6159_CURRENT_ROUTE),
    ("H6159", "pact1.1-fw1.07", "music.bloom", "refused", UNLISTED_PROTOCOL),
    ("H6159", "pact1.1-fw1.07", "music.radiant", "refused", UNLISTED_PROTOCOL),
    ("H6159", "pact1.1", "effect.single-layer.", "refused", DIY_DESTINATION_FROM_ONE),
    ("H6159", "pact2.1", "color_temp.", "differs", H6159_PICKER_KELVIN),
    ("H6159", "pact2.1", "effect.single-layer.", "refused", DIY_DESTINATION_FROM_ONE),
    ("H6159", "pact2.1-fw1.02", "scene.disco", "extra", H6159_CURRENT_ROUTE),
    ("H6159", "pact2.1-fw1.02", "scene.dusk", "extra", H6159_CURRENT_ROUTE),
    ("H6159", "pact2.1-fw1.02", "music.soft", "extra", H6159_CURRENT_ROUTE),
    ("H6159", "pact2.1-fw2.04.00-hw2.01", "music.bloom", "differs", H6159_MUSIC_BODY),
    ("H6159", "pact2.1-fw2.04.00-hw3.00", "music.bloom", "differs", H6159_MUSIC_BODY),
    ("H6159", "pact2.1-fw2.04.00-hw3.03", "music.bloom", "differs", H6159_MUSIC_BODY),
    ("H6159", "pact2.1-fw2.04.00-hw3.05", "music.bloom", "differs", H6159_MUSIC_BODY),
    ("H6159", "pact2.1-fw2.04.00-hw3.99", "music.bloom", "differs", H6159_MUSIC_BODY),
    ("H6159", "pact2.1-fw2.04.00-hw2.01", "music.radiant", "refused", H6159_MUSIC_NAME),
    ("H6159", "pact2.1-fw2.04.00-hw3.00", "music.radiant", "refused", H6159_MUSIC_NAME),
    ("H6159", "pact2.1-fw2.04.00-hw3.03", "music.radiant", "refused", H6159_MUSIC_NAME),
    ("H6159", "pact2.1-fw2.04.00-hw3.05", "music.radiant", "refused", H6159_MUSIC_NAME),
    ("H6159", "pact2.1-fw2.04.00-hw3.99", "music.radiant", "refused", H6159_MUSIC_NAME),
    ("H6159", "fw1.07.02", "brightness.1", "extra", H6159_NO_ID),
    ("H6159", "fw1.07.02", "brightness.50", "extra", H6159_NO_ID),
    ("H6159", "fw1.07.02", "query.brightness", "extra", H6159_NO_ID),
    ("H6159", "fw1.07.02", "query.colour_mode", "extra", H6159_NO_ID),
    ("H6159", "fw1.07.02", "color_temp.", "extra", H6159_NO_ID),
    ("H6159", "fw1.07.02", "rgb.", "extra", H6159_NO_ID),
    ("H6159", "fw1.07.02", "scene.", "extra", H6159_NO_ID),
    ("H6159", "fw1.07.02", "music.dynamic", "extra", H6159_NO_ID),
    ("H6159", "fw1.07.02", "music.soft", "extra", H6159_NO_ID),
    ("H6159", "fw1.07.02", "music.bloom", "extra", H6159_NO_ID),
    ("H6159", "fw1.07.02", "effect.music.", "extra", H6159_NO_ID),
    *(
        ("H6138", label, "effect.single-layer.template:single:0:0", "refused", reason)
        for label, reason in (
            *(
                (label, "Editor Apply uses its allocated DIY code (1-240); master substituted FE for request zero.")
                for label in ("original-controller-name-fw", "original-controller-versions", "pact10.1-", "pact10.2-")
            ),
            *(
                (label, "The unlisted-pair fallback requires an allocated DIY code; master substituted FE for zero.")
                for label in ("pact1.1-", "pact10.0-", "pact10.3-")
            ),
        )
    ),
    *(
        (
            "H6138",
            label,
            name,
            "extra",
            "Without a protocol ID the reference opens the original H6138 controls; master withheld these operations.",
        )
        for label in ("fw1.07.02-hw1.00.01", "original-controller-name-pact1.none")
        for name in (
            "brightness.1",
            "brightness.100",
            "brightness.50",
            "color_temp.",
            "rgb.",
            "music.dynamic",
            "music.soft",
            "music.bloom",
            "effect.music.",
            "scene.",
            "query.brightness",
            "query.colour_mode",
        )
    ),
    *(
        (
            "H6138",
            label,
            name,
            kind,
            "Master used the original controller; this parsed pair is unlisted and rebuild uses the 10/2 fallback.",
        )
        for label in ("pact1.1-", "pact10.0-")
        for name, kind in (
            ("brightness.0", "extra"),
            ("brightness.1", "differs"),
            ("brightness.100", "differs"),
            ("brightness.50", "differs"),
            ("rgb.", "differs"),
            ("color_temp.", "differs"),
            ("music.dynamic", "differs"),
            ("effect.music.", "differs"),
        )
    ),
    *(
        (
            "H6138",
            label,
            name,
            kind,
            "The unlisted-pair fallback offers type 39 scenes and music rather than master's firmware-gated originals.",
        )
        for label, name, kind in (
            ("pact1.1-fw1.02", "music.soft", "extra"),
            ("pact1.1-fw1.02", "scene.", "extra"),
            *(
                (label, "music.soft", "differs")
                for label in ("pact1.1-fw1.03", "pact1.1-fw1.06", "pact1.1-fw1.07", "pact10.0-")
            ),
            *(
                (label, name, "refused")
                for label in ("pact1.1-fw1.07", "pact10.0-")
                for name in ("music.bloom", "music.radiant")
            ),
        )
    ),
    *(
        (
            "H6138",
            label,
            "color_temp.",
            "differs",
            "The type 39 Kelvin slider puts the Kelvin-derived RGB in both fields; master put white in the first.",
        )
        for label in ("pact10.1-", "pact10.2-")
    ),
    *(
        ("H6138", "pact10.3-", name, kind, UNLISTED_PROTOCOL)
        for name, kind in (
            ("color_temp.", "differs"),
            ("music.dynamic", "extra"),
            ("music.soft", "extra"),
            ("music.bloom", "extra"),
            ("effect.music.", "extra"),
        )
    ),
    *(
        ("H6138", label, name, kind, reason)
        for label in (
            "original-controller-name-fw1.07",
            "original-controller-versions",
            "pact10.2-fw2.04.00-hw2.01.",
            *(f"pact10.1-fw2.04.00-hw{band}." for band in ("2.01", "3.00", "3.03", "3.05", "3.99")),
        )
        for name, kind, reason in (
            ("music.bloom", "differs", "The reference defaults bloom to seven colours; master sent only red."),
            ("music.radiant", "refused", "The reference names selector 0x31 shiny, not radiant."),
        )
    ),
    *(
        ("H6139", label, name, kind, H6139_UNLISTED_CONTROLLER)
        for label in ("pact1.1-", "pact10.0-")
        for name, kind in (("brightness.0", "extra"), ("brightness.1", "differs"), ("brightness.50", "differs"))
    ),
    ("H6139", "pact1.1-", "rgb.", "differs", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact1.1-", "color_temp.", "differs", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact1.1-", "music.dynamic", "differs", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact1.1-", "effect.music.", "differs", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact10.0", "rgb.", "differs", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact10.0", "color_temp.", "differs", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact10.0", "music.dynamic", "differs", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact10.0", "effect.music.", "differs", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact1.1-fw1.03", "music.soft", "differs", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact1.1-fw1.06", "music.soft", "differs", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact1.1-fw1.07", "music.soft", "differs", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact10.0", "music.soft", "differs", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact1.1-fw1.07", "music.bloom", "refused", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact1.1-fw1.07", "music.radiant", "refused", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact10.0", "music.bloom", "refused", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact10.0", "music.radiant", "refused", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact1.1-fw1.02", "music.soft", "extra", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact1.1-fw1.02", "scene.disco", "extra", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact1.1-fw1.02", "scene.dusk", "extra", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact1.1-fw1.02", "scene.sunrise", "extra", H6139_UNLISTED_CONTROLLER),
    ("H6139", "pact10.1-", "color_temp.", "differs", H6139_KELVIN_COMPANION),
    ("H6139", "pact10.2-", "color_temp.", "differs", H6139_KELVIN_COMPANION),
    ("H6139", "pact10.3-", "color_temp.", "differs", UNLISTED_PROTOCOL),
    ("H6139", "pact10.3", "music.dynamic", "extra", UNLISTED_PROTOCOL),
    ("H6139", "pact10.3", "music.soft", "extra", UNLISTED_PROTOCOL),
    ("H6139", "pact10.3", "music.bloom", "extra", UNLISTED_PROTOCOL),
    ("H6139", "pact10.3", "effect.music.", "extra", UNLISTED_PROTOCOL),
    ("H6139", "fw1.07.02", "brightness.1", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "fw1.07.02", "brightness.5", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "fw1.07.02", "rgb.", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "fw1.07.02", "color_temp.", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "fw1.07.02", "music.dynamic", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "fw1.07.02", "music.soft", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "fw1.07.02", "music.bloom", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "fw1.07.02", "effect.music.", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "fw1.07.02", "query.brightness", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "fw1.07.02", "query.colour_mode", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "fw1.07.02", "scene.", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "original-controller-name-pact1.none", "brightness.1", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "original-controller-name-pact1.none", "brightness.5", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "original-controller-name-pact1.none", "rgb.", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "original-controller-name-pact1.none", "color_temp.", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "original-controller-name-pact1.none", "music.dynamic", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "original-controller-name-pact1.none", "music.soft", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "original-controller-name-pact1.none", "music.bloom", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "original-controller-name-pact1.none", "effect.music.", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "original-controller-name-pact1.none", "query.brightness", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "original-controller-name-pact1.none", "query.colour_mode", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "original-controller-name-pact1.none", "scene.", "extra", H6139_ORIGINAL_CONTROLLER),
    ("H6139", "original-controller-name-fw1.07", "music.bloom", "differs", H6139_MUSIC_COMPANIONS),
    ("H6139", "original-controller-name-fw1.07", "music.radiant", "refused", H6139_MUSIC_COMPANIONS),
    ("H6139", "original-controller-versions", "music.bloom", "differs", H6139_MUSIC_COMPANIONS),
    ("H6139", "original-controller-versions", "music.radiant", "refused", H6139_MUSIC_COMPANIONS),
    ("H6139", "pact10.2", "music.bloom", "differs", H6139_MUSIC_COMPANIONS),
    ("H6139", "pact10.2", "music.radiant", "refused", H6139_MUSIC_COMPANIONS),
    ("H6139", "pact10.1-fw2.04.00-hw2.01.", "music.bloom", "differs", H6139_MUSIC_COMPANIONS),
    ("H6139", "pact10.1-fw2.04.00-hw2.01.", "music.radiant", "refused", H6139_MUSIC_COMPANIONS),
    ("H6139", "pact10.1-fw2.04.00-hw3.00.", "music.bloom", "differs", H6139_MUSIC_COMPANIONS),
    ("H6139", "pact10.1-fw2.04.00-hw3.00.", "music.radiant", "refused", H6139_MUSIC_COMPANIONS),
    ("H6139", "pact10.1-fw2.04.00-hw3.03.", "music.bloom", "differs", H6139_MUSIC_COMPANIONS),
    ("H6139", "pact10.1-fw2.04.00-hw3.03.", "music.radiant", "refused", H6139_MUSIC_COMPANIONS),
    ("H6139", "pact10.1-fw2.04.00-hw3.05.", "music.bloom", "differs", H6139_MUSIC_COMPANIONS),
    ("H6139", "pact10.1-fw2.04.00-hw3.05.", "music.radiant", "refused", H6139_MUSIC_COMPANIONS),
    ("H6139", "pact10.1-fw2.04.00-hw3.99.", "music.bloom", "differs", H6139_MUSIC_COMPANIONS),
    ("H6139", "pact10.1-fw2.04.00-hw3.99.", "music.radiant", "refused", H6139_MUSIC_COMPANIONS),
    ("H6139", "original-controller-name-fw", "effect.single-layer.", "refused", DIY_DESTINATION_FROM_ONE),
    ("H6139", "original-controller-versions", "effect.single-layer.", "refused", DIY_DESTINATION_FROM_ONE),
    *(
        ("H6139", label, "effect.single-layer.", "refused", reason)
        for label, reason in (
            ("pact10.1-", DIY_DESTINATION_FROM_ONE),
            ("pact10.2-", DIY_DESTINATION_FROM_ONE),
            *(
                (label, "The newest-listed fallback refuses DIY destination zero; master accepted it.")
                for label in ("pact1.1-", "pact10.0-", "pact10.3-")
            ),
        )
    ),
    ("H6046", "pact", "segment.color_temp.first", "differs", H6046_BAR_KELVIN),
    ("H6046", "unidentified", "boolean.left_bar_enabled.", "extra", H6046_NO_PROTOCOL),
    ("H6046", "unidentified", "boolean.right_bar_enabled.", "extra", H6046_NO_PROTOCOL),
    ("H6046", "unidentified", "color_temp.", "extra", H6046_NO_PROTOCOL),
    ("H6046", "unidentified", "effect.", "extra", H6046_NO_PROTOCOL),
    ("H6046", "unidentified", "music.", "extra", H6046_NO_PROTOCOL),
    ("H6046", "unidentified", "query.colour_mode", "extra", H6046_NO_PROTOCOL),
    ("H6046", "unidentified", "query.segments.", "extra", H6046_NO_PROTOCOL),
    ("H6046", "unidentified", "rgb.", "extra", H6046_NO_PROTOCOL),
    ("H6046", "unidentified", "scene.", "extra", H6046_NO_PROTOCOL),
    ("H6046", "unidentified", "segment.brightness.", "extra", H6046_NO_PROTOCOL),
    ("H6046", "unidentified", "segment.color.all", "extra", H6046_NO_PROTOCOL),
    ("H6046", "unidentified", "segment.color.first", "extra", H6046_NO_PROTOCOL),
    ("H6046", "unidentified", "segment.color.half", "extra", H6046_NO_PROTOCOL),
    ("H6046", "unidentified", "segment.color.two_groups", "extra", H6046_NO_PROTOCOL),
    ("H6046", "unidentified", "segment.color_temp.", "extra", H6046_NO_PROTOCOL),
    ("H6053", "pact1.1-fw", "effect.single-layer.template:single:0:0", "refused", H6053_PALETTE_DESTINATION),
    ("H6053", "pact2.1-fw", "effect.single-layer.template:single:0:0", "refused", H6053_PALETTE_DESTINATION),
    *(
        ("H6053", label, "query.segments.1", "refused", H6053_PAIRED_STATUS)
        for label in (
            "fw1.00.10-hw0.00.00",
            "fw1.01.00-hw0.00.00",
            "pact1.1-fw1.00.11-hw1.00.00",
            "pact1.1-fw1.00.12-hw0.99.99",
            "pact1.1-fw1.01.00-hw0.00.00",
            "pact1.1-fw1.08.00-hw0.00.00",
            "pact2.1-fw1.00.10-hw0.00.00",
            "pact2.1-fw1.01.00-hw0.00.00",
            "pact2.1-fw1.08.00-hw0.00.00",
        )
    ),
    *(
        ("H6053", label, "segment.color_temp.first", "differs", H6053_BAR_KELVIN)
        for label in (
            "fw1.00.12-hw1.00.00",
            "pact1.1-fw1.00.12-hw1.00.00",
            "pact1.1-fw1.01.00-hw1.00.00",
            "pact1.1-fw1.08.00-hw1.00.00",
            "pact2.1-fw1.00.99-hw1.00.00",
            "pact2.1-fw1.01.00-hw1.00.00",
            "pact2.1-fw1.07.99-hw1.00.00",
            "pact2.1-fw1.08.00-hw1.00.00",
            "pact3.1-fw1.01.00-hw1.00.00",
        )
    ),
    *(
        ("H6053", label, name, "extra", H6053_BRIGHTNESS_WITHOUT_PROTOCOL_ID)
        for label in _H6053_NO_ID
        for name in ("brightness.0", "brightness.1", "brightness.50", "brightness.100", "query.brightness")
    ),
    *(
        ("H6053", label, name, "extra", H6053_MUSIC_WITHOUT_PROTOCOL_ID)
        for label in _H6053_NO_ID
        for name in (
            "music.energetic",
            "music.energetic.sensitivity_50",
            "music.rhythm",
            "music.impact",
            "music.spray",
            "music.beat",
            "music.torch",
            "music.rainbow_ring",
            "music.glitter",
            "effect.music.template:music:energetic",
        )
    ),
    *(
        ("H6053", "fw1.01.00-hw0.00.00", name, "extra", H6053_SCENES_WITHOUT_PROTOCOL_ID)
        for name in ("scene.desert b", "scene.meteor", "scene.tunnel")
    ),
    *(
        ("H6053", "pact3.1-fw1.01.00-hw1.00.00", name, "extra", UNLISTED_PROTOCOL)
        for name in (
            "brightness.0",
            "brightness.1",
            "brightness.50",
            "brightness.100",
            "query.brightness",
            "music.energetic",
            "music.energetic.sensitivity_50",
            "music.rhythm",
            "music.impact",
            "music.spray",
            "effect.music.template:music:energetic",
            "scene.desert b",
            "scene.meteor",
            "scene.tunnel",
        )
    ),
    *(
        ("H6117", label, name, kind, reason)
        for labels, names, kind, reason in H6117_REFERENCE_DIFFERENCES
        for label in labels
        for name in names
    ),
    ("H6179", "", "scene.disco", "refused", H6179_LOCAL_SCENES),
    ("H6179", "", "scene.dusk", "refused", H6179_LOCAL_SCENES),
    ("H6179", "", "scene.sunrise", "refused", H6179_LOCAL_SCENES),
    ("H6179", "pact10.1", "boolean.limit.", "extra", H6179_CURRENT_LIMIT),
    ("H6179", "unidentified", "boolean.limit.", "extra", H6179_CURRENT_LIMIT),
    ("H6179", "pact10.1", "effect.single-layer.template:single:0:0", "differs", H6179_PALETTE_ROUTE),
    ("H6179", "unidentified", "effect.single-layer.template:single:0:0", "extra", H6179_PALETTE_ROUTE),
    ("H7020", "pact", "color_temp.", "differs", H7020_KELVIN),
    ("H7020", "pact", "geometry.strings1.color_temp.", "differs", H7020_KELVIN),
    ("H7020", "pact", "geometry.strings2.color_temp.", "differs", H7020_KELVIN),
    ("H7020", "pact", "geometry.strings1.scene.nebula", "differs", H7020_STOCK_GEOMETRY),
    ("H7020", "pact", "scene.dreamland", "extra", H7020_STOCK_GEOMETRY),
    ("H7020", "pact", "scene.nebula", "extra", H7020_STOCK_GEOMETRY),
    ("H7020", "pact", "scene.twilight", "extra", H7020_STOCK_GEOMETRY),
    ("H7020", "pact", "effect.advanced.template:native-diy:17", "differs", H7020_SAVED_SPIN),
    ("H7020", "pact", "geometry.strings1.effect.advanced.template:native-diy:17", "differs", H7020_SAVED_SPIN),
    ("H7020", "pact", "geometry.strings2.effect.advanced.template:native-diy:17", "differs", H7020_SAVED_SPIN),
    ("H600A", "unidentified", "effect.single-layer.", "refused", DIY_DESTINATION_FROM_ONE),
    ("H601C", "unidentified", "effect.single-layer.", "refused", DIY_DESTINATION_FROM_ONE),
    ("H6020", "unidentified", "color_temp.below_min", "differs", H6020_LIVE_KELVIN_RANGE),
    ("H6020", "unidentified", "color_temp.min", "differs", H6020_LIVE_KELVIN_RANGE),
    ("H6020", "unidentified", "query.firmware", "extra", H6020_VERSION_READS),
    ("H6020", "unidentified", "query.hardware", "extra", H6020_VERSION_READS),
    ("H6076", "pact1.1", "query.colour_mode", "differs", LIVE_SCREEN_COLOUR_MODE_SELECTOR),
    ("H6076", "fw1.02.00", "query.colour_mode", "differs", LIVE_SCREEN_COLOUR_MODE_SELECTOR),
    ("H6076", "pact2.1", "query.colour_mode", "differs", H6076_COMBINED_STATUS),
    ("H6076", "pact2.1", "query.brightness", "refused", H6076_COMBINED_STATUS),
    ("H6076", "pact2.1", "query.segments.", "differs", H6076_COMBINED_STATUS),
    ("H6076", "pact2.1", "boolean.gradual.query", "differs", H6076_COMBINED_STATUS),
    ("H6076", "", "effect.single-layer.template:paint", "differs", PAINT_TEMPLATE_BLACK_BACKGROUND),
    ("H6076", "fw1.02.00", "color_temp.below_min", "differs", H6076_KELVIN_WITHOUT_PROTOCOL_ID),
    ("H60A1", "", "query.bulk_status", "refused", H60A1_STANDARD_MODE_QUERY),
    ("H60A1", "", "query.colour_mode", "differs", H60A1_STANDARD_MODE_QUERY),
    ("H60A6", "pact2.1-fw", "boolean.", "extra", UNLISTED_PROTOCOL),
    ("H60A6", "pact2.1-fw", "color_temp.", "extra", UNLISTED_PROTOCOL),
    ("H60A6", "pact2.1-fw", "power_on_behaviour.query", "extra", UNLISTED_PROTOCOL),
    ("H60A6", "pact2.1-fw", "query.bulk_status", "differs", UNLISTED_PROTOCOL),
    ("H60A6", "pact2.1-fw", "query.colour_mode", "differs", UNLISTED_PROTOCOL),
    ("H60A6", "pact2.1-fw", "query.segments.", "extra", UNLISTED_PROTOCOL),
    ("H60A6", "pact2.1-fw", "rgb.", "extra", UNLISTED_PROTOCOL),
    ("H60A6", "pact2.1-fw", "segment.color.all", "extra", UNLISTED_PROTOCOL),
    ("H60A6", "pact2.1-fw", "segment.color.first", "extra", UNLISTED_PROTOCOL),
    ("H60A6", "pact2.1-fw", "segment.color.half", "extra", UNLISTED_PROTOCOL),
    ("H60A6", "pact2.1-fw", "segment.color.two_groups", "extra", UNLISTED_PROTOCOL),
    ("H60A6", "pact2.1-fw", "segment.color_temp.", "extra", UNLISTED_PROTOCOL),
    ("H6199", "pact1-telink-fw1.6.1", "video.mode.part_sound_sat50", "extra", PACT_1_1_NO_SOUND),
    ("H6199", "pact1.1-fw1.07.02-hw3.02.01", "video.mode.part_sound_sat50", "extra", PACT_1_1_NO_SOUND),
    ("H6199", "pact1.1-fw1.10.04-hw3.03.99", "video.mode.part_sound_sat50", "extra", PACT_1_1_NO_SOUND),
    ("H6199", "pact1.1-fw1.10.04-hw3.05.00", "video.mode.part_sound_sat50", "extra", PACT_1_1_NO_SOUND),
    ("H6199", "pact1.1-fw1.10.04-hw3.03.99", "video.white_balance", "extra", PACT_1_1_NO_WHITE_BALANCE),
    ("H6199", "pact1.1-fw1.10.04-hw3.04.00", "video.white_balance", "extra", PACT_1_1_NO_WHITE_BALANCE),
    ("H6199", "pact1.1-fw1.10.04-hw3.05.00", "video.white_balance", "extra", PACT_1_1_NO_WHITE_BALANCE),
    ("H6199", "pact5.1-", "dreamview.", "extra", UNLISTED_DREAMVIEW),
    ("H618A", "pact3-hw3", "query.segments.5", "extra", SEGMENT_PAGE_LIMIT),
    ("H618A", "pact3-hw3", "scene.flying", "extra", CHIP_3_SCENE_FORMAT_1),
    ("H617A", "fw1.6-hw1.0.2", "scene.flying", "refused", SCENE_FORMAT_AT_HARDWARE_1_00_03),
    ("H617A", "", "query.colour_mode", "differs", LIVE_SCREEN_COLOUR_MODE_SELECTOR),
    ("H617C", "fw1.06.00-hw1.00.02", "scene.awaken c", "refused", SCENE_FORMAT_AT_HARDWARE_1_00_03),
    ("H617C", "fw1.06.00-hw1.00.02", "scene.green reign", "refused", SCENE_FORMAT_AT_HARDWARE_1_00_03),
    ("H617E", "fw1.06.00-hw1.00.02", "scene.green reign", "refused", SCENE_FORMAT_AT_HARDWARE_1_00_03),
    ("H617E", "", "query.colour_mode", "differs", LIVE_SCREEN_COLOUR_MODE_SELECTOR),
    ("H617F", "", "query.colour_mode", "differs", LIVE_SCREEN_COLOUR_MODE_SELECTOR),
    ("H619A", "fw1.05.99-hw1.00.02", "scene.awaken c", "refused", SCENE_FORMAT_REQUIRES_QUALIFIED_VERSIONS),
    ("H619A", "fw1.05.99-hw1.00.02", "scene.green reign", "refused", SCENE_FORMAT_REQUIRES_QUALIFIED_VERSIONS),
    ("H619A", "fw1.06.00-hw1.00.01", "scene.awaken c", "refused", SCENE_FORMAT_REQUIRES_QUALIFIED_VERSIONS),
    ("H619A", "fw1.06.00-hw1.00.01", "scene.green reign", "refused", SCENE_FORMAT_REQUIRES_QUALIFIED_VERSIONS),
    ("H612A", "pact", "geometry.ic1.music.day_and_night", "extra", DAY_AND_NIGHT_MIN_PIECE),
    ("H612A", "pact", "geometry.ic1.scene.awaken c", "differs", SCENE_AS_CATALOGUED),
    ("H612A", "pact", "geometry.ic1.scene.dracarys", "differs", SCENE_AS_CATALOGUED),
    ("H612A", "pact", "geometry.ic1.scene.green reign", "differs", SCENE_AS_CATALOGUED),
    ("H612A", "pact", "geometry.ic1.effect.advanced.template:native-diy:501", "differs", SCENE_AS_CATALOGUED),
    ("H612A", "unidentified", "boolean.gradual.", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "color_temp.", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "effect.", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "geometry.ic1.color_temp.", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "geometry.ic1.effect.", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "geometry.ic1.music.", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "geometry.ic1.query.segments.", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "geometry.ic1.rgb.", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "geometry.ic1.scene.", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "geometry.ic1.segment.brightness.", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "geometry.ic1.segment.color.all", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "geometry.ic1.segment.color.first", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "geometry.ic1.segment.color.half", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "geometry.ic1.segment.color.two_groups", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "geometry.ic1.segment.color_temp.", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "music.", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "power_on_behaviour.query", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "query.colour_mode", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "query.segments.", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "rgb.", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "scene.", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "segment.brightness.", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "segment.color.all", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "segment.color.first", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "segment.color.half", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "segment.color.two_groups", "extra", UNLISTED_PROTOCOL),
    ("H612A", "unidentified", "segment.color_temp.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "pact", "query.colour_mode", "differs", LIVE_SCREEN_COLOUR_MODE_SELECTOR),
    ("H61E5", "pact", "scene.universe", "differs", SCENE_AS_CATALOGUED),
    ("H61E5", "pact", "geometry.ic30.scene.universe", "differs", SCENE_AS_CATALOGUED),
    ("H61E5", "pact", "geometry.ic1.scene.forest", "differs", SCENE_AS_CATALOGUED),
    ("H61E5", "pact", "geometry.ic1.scene.sports", "differs", SCENE_AS_CATALOGUED),
    ("H61E5", "pact", "geometry.ic1.scene.universe", "differs", SCENE_AS_CATALOGUED),
    ("H61E5", "pact", "geometry.ic1.effect.advanced.template:native-diy:501", "differs", SCENE_AS_CATALOGUED),
    ("H61E5", "unidentified", "boolean.gradual.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "color_temp.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "effect.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic1.color_temp.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic1.effect.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic1.music.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic1.query.segments.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic1.rgb.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic1.scene.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic1.segment.brightness.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic1.segment.color.all", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic1.segment.color.first", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic1.segment.color.half", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic1.segment.color.two_groups", "extra", UNLISTED_PROTOCOL),
    ("H70C2", "unidentified", "query.segments.4", "refused", H70C2_SECTIONS),
    ("H70C2", "unidentified", "query.segments.5", "refused", H70C2_SECTIONS),
    ("H70C2", "unidentified", "rgb.", "differs", H70C2_SECTIONS),
    ("H70C2", "unidentified", "segment.brightness.all.", "refused", H70C2_SECTIONS),
    ("H70C2", "unidentified", "segment.color.all", "refused", H70C2_SECTIONS),
    ("H70C2", "unidentified", "segment.color.two_groups", "refused", H70C2_SECTIONS),
    ("H70C2", "unidentified", "music.fountain", "differs", H70C2_MUSIC),
    ("H70C2", "unidentified", "music.hopping", "differs", H70C2_MUSIC),
    ("H70C2", "unidentified", "music.separation", "differs", H70C2_MUSIC),
    ("H70C2", "unidentified", "music.shiny", "differs", H70C2_MUSIC),
    ("H61E5", "unidentified", "geometry.ic30.color_temp.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic30.effect.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic30.music.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic30.query.segments.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic30.rgb.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic30.scene.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic30.segment.brightness.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic30.segment.color.all", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic30.segment.color.first", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic30.segment.color.half", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "geometry.ic30.segment.color.two_groups", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "music.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "query.colour_mode", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "query.segments.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "rgb.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "scene.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "segment.brightness.", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "segment.color.all", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "segment.color.first", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "segment.color.half", "extra", UNLISTED_PROTOCOL),
    ("H61E5", "unidentified", "segment.color.two_groups", "extra", UNLISTED_PROTOCOL),
    ("H617A", "", "scene.mother's day", "differs", SCENE_AS_CATALOGUED),
    (
        "H617A",
        "",
        "effect.advanced.template:native-diy:501",
        "differs",
        INITIALISED_LAYERED_BACKGROUND,
    ),
    ("H618A", "", "scene.mother's day", "differs", SCENE_AS_CATALOGUED),
    ("H617E", "fw1.0", "scene.dreamland-b", "differs", SCENE_AS_CATALOGUED),
    ("H618A", "fw1.06.00-hw1.00.01", "query.segments.", "differs", SECTIONS_WITH_LEVELS),
    ("H618A", "legacy", "query.segments.", "differs", SECTIONS_WITH_LEVELS),
    ("H618A", "pact3.1-fw1.05.00-hw2.99.99", "query.segments.", "differs", SECTIONS_WITH_LEVELS),
    ("H618A", "fw1.06.00-hw1.00.01", "query.segments.5", "extra", SECTIONS_WITH_LEVELS),
    ("H618A", "legacy", "query.segments.5", "extra", SECTIONS_WITH_LEVELS),
    ("H618A", "pact3.1-fw1.05.00-hw2.99.99", "query.segments.5", "extra", SECTIONS_WITH_LEVELS),
    ("H619A", "fw1.05.99-hw1.00.02", "query.segments.", "differs", SECTIONS_WITH_LEVELS),
    ("H619A", "fw1.06.00-hw1.00.01", "query.segments.", "differs", SECTIONS_WITH_LEVELS),
    ("H619A", "fw1.05.99-hw1.00.02", "query.segments.4", "extra", SECTIONS_WITH_LEVELS),
    ("H619A", "fw1.06.00-hw1.00.01", "query.segments.4", "extra", SECTIONS_WITH_LEVELS),
    ("H60A6", "fw1.00.41-hw1.04.02", "boolean.panel_enabled.", "extra", PRODUCT_TYPE_SETTINGS),
    ("H60A6", "fw1.00.41-hw1.04.02", "boolean.ring_enabled.", "extra", PRODUCT_TYPE_SETTINGS),
    ("H60A6", "fw1.00.41-hw1.04.02", "power_on_behaviour.query", "extra", PRODUCT_TYPE_SETTINGS),
    ("H60A6", "fw1.00.41-hw1.04.02", "query.bulk_status", "differs", PRODUCT_TYPE_SETTINGS),
    ("H60A6", "fw1.00.41-hw1.04.02", "query.colour_mode", "differs", PRODUCT_TYPE_SETTINGS),
    ("H60A6", "fw1.00.42-hw1.04.03", "boolean.panel_enabled.", "extra", PRODUCT_TYPE_SETTINGS),
    ("H60A6", "fw1.00.42-hw1.04.03", "boolean.ring_enabled.", "extra", PRODUCT_TYPE_SETTINGS),
    ("H60A6", "fw1.00.42-hw1.04.03", "power_on_behaviour.query", "extra", PRODUCT_TYPE_SETTINGS),
    ("H60A6", "fw1.00.42-hw1.04.03", "query.bulk_status", "differs", PRODUCT_TYPE_SETTINGS),
    ("H60A6", "fw1.00.42-hw1.04.03", "query.colour_mode", "differs", PRODUCT_TYPE_SETTINGS),
)

# Identities the rules cannot resolve on purpose: master decides them without a value the rebuild waits for.
NOT_READY_PINNED = {
    ("H6159", "original-controller-name"): "the original name supplies neither controller firmware nor hardware",
    ("H6159", "pact1.1"): "setup requires firmware and hardware; this identity supplies neither",
    ("H6159", "pact2.1"): "setup requires firmware and hardware; this identity supplies neither",
    ("H6159", "unidentified"): "setup requires firmware and hardware; this identity supplies neither",
    ("H6138", "original-controller-name"): "its music selector requires firmware, absent from this name-only record",
    ("H6138", "pact1.1"): "the unlisted fallback needs versions, absent from this pair-only record",
    ("H6138", "pact10.1"): "the later music modes require versions, absent from this pair-only record",
    ("H6138", "unidentified"): "its music selector needs firmware, absent from this unidentified record",
    ("H6139", "original-controller-name"): "its rules read firmware, which this recorded identity does not supply",
    ("H6139", "pact1.1"): "its rules read firmware, which this recorded identity does not supply",
    ("H6139", "pact10.1"): "its music rule reads firmware and hardware, which this recorded identity does not supply",
    ("H6139", "unidentified"): "its rules read firmware, which an unidentified lamp has not reported",
    ("H6053", "pact1.1"): "setup requires firmware and hardware; this recorded identity supplies neither",
    ("H6053", "pact1.1-fw1.00.12"): "its section rule requires hardware; this recorded identity supplies none",
    ("H6053", "pact2.1"): "setup requires firmware and hardware; this recorded identity supplies neither",
    ("H6053", "pact3.1"): "setup requires firmware and hardware; this recorded identity supplies neither",
    ("H6053", "unidentified"): "setup requires firmware and hardware; this recorded identity supplies neither",
    ("H6076", "pact1.1"): "its music rule reads firmware, which this recorded identity does not supply",
    ("H6076", "pact2.1"): "its music rule reads firmware, which this recorded identity does not supply",
    ("H6076", "unidentified"): "its music rule reads firmware, which an unidentified lamp has not reported",
    ("H60A1", "pact1.1"): "setup requires firmware and hardware; this recorded identity supplies neither",
    ("H60A1", "pact1.2"): "setup requires firmware and hardware; this recorded identity supplies neither",
    ("H60A1", "pact2.1"): "setup requires firmware and hardware; this recorded identity supplies neither",
    ("H60A1", "unidentified"): "setup requires firmware and hardware; this recorded identity supplies neither",
    ("H60A6", "pact1.1"): "setup requires firmware and hardware; this recorded identity supplies neither",
    ("H60A6", "pact1.2"): "setup requires firmware and hardware; this recorded identity supplies neither",
    ("H60A6", "pact1.3"): "setup requires firmware and hardware; this recorded identity supplies neither",
    ("H60A6", "pact1.4"): "setup requires firmware and hardware; this recorded identity supplies neither",
    ("H60A6", "pact2.1"): "setup requires firmware and hardware; this recorded identity supplies neither",
    ("H60A6", "unidentified"): "setup requires firmware and hardware; this recorded identity supplies neither",
    ("H6117", "pact1.1"): "its independent rules require firmware and hardware, neither recorded here",
    ("H6117", "pact2.1"): "its independent rules require firmware and hardware, neither recorded here",
    ("H6117", "unidentified"): "its independent rules require firmware and hardware, neither recorded here",
    ("H617A", "unidentified"): "its rules read firmware and hardware, which an unidentified lamp has not reported",
    ("H617C", "unidentified"): "its rules read firmware and hardware, which an unidentified lamp has not reported",
    ("H617E", "unidentified"): "its rules read firmware and hardware, which an unidentified lamp has not reported",
    ("H617F", "unidentified"): "its rules read firmware and hardware, which an unidentified lamp has not reported",
    ("H618A", "unidentified"): "its rules read firmware and hardware, which an unidentified lamp has not reported",
    ("H6199", "no-pact"): "setup waits for its firmware and hardware, neither of them reported",
    ("H619A", "unidentified"): "its rules read firmware and hardware, which an unidentified lamp has not reported",
}
