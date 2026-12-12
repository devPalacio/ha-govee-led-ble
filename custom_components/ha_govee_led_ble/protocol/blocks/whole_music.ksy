meta:
  id: whole_music
  title: Whole-device music selectors with automatic or fixed colour
  imports:
    - selectors
    - shared_values
doc: |
  Selector 0x03 is a lamp's only music mode, so it carries no mode code: any
  nonzero first byte chooses a fixed colour. Selector 0x0e starts with the
  dynamic or soft mode code. Each body is also the lamp's mode reply.
seq:
  - id: header
    contents: [0x33, 0x05]
  - id: selector
    type: u1
    enum: selector
    valid:
      in-enum: true
  - id: body
    size: 16
    type:
      switch-on: selector
      cases:
        'selector::single': single_music
        'selector::styled': styled_music
  - id: checksum
    type: u1
enums:
  selector:
    0x03: single
    0x0e: styled
types:
  single_music:
    seq:
      - id: colour_flag
        type: u1
      - id: sensitivity
        type: u1
        valid:
          max: 99
      - id: rgb
        type: shared_values::rgb
        if: has_fixed_colour
      - id: unknown_tail
        size-eos: true
    instances:
      has_fixed_colour:
        value: colour_flag != 0
  styled_music:
    seq:
      - id: mode_id
        type: u1
        enum: selectors::music_mode
        valid:
          any-of: [selectors::music_mode::dynamic, selectors::music_mode::soft]
      - id: sensitivity
        type: u1
        valid:
          max: 99
      - id: has_fixed_colour
        type: u1
        valid:
          max: 1
      - id: rgb
        type: shared_values::rgb
        if: has_fixed_colour == 1
      - id: unknown_tail
        size-eos: true
