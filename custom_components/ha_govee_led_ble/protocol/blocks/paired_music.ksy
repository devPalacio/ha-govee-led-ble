meta:
  id: paired_music
  title: Two-bar music selector
  endian: be
  imports:
    - shared_values
seq:
  - id: header
    contents: [0x33, 0x05]
  - id: selector
    type: u1
    valid:
      any-of: [0x0c, 0x13]
  - id: body
    type: music_write(selector)
  - id: checksum
    type: u1
types:
  music_write:
    params:
      - id: selector
        type: u1
    seq:
      - id: mode
        type: u1
      - id: sensitivity
        type: u1
        valid:
          max: 99
      - id: style
        type: u1
        if: is_rhythm
      - id: fixed
        type: u1
        if: is_base
        valid:
          any-of: [0, 1]
      - id: mask
        type: u1
        if: is_base and fixed == 1
        valid:
          any-of: [1, 16, 17]
      - id: rgb
        type: shared_values::rgb
        if: is_base and fixed == 1
      - id: padding
        size: '14 - (is_rhythm ? 1 : 0) - (is_base ? 1 : 0) - (is_base and fixed == 1 ? 4 : 0)'
    instances:
      is_rhythm:
        value: '(selector == 0x0c and mode == 5) or (selector == 0x13 and mode == 3)'
      is_base:
        value: '(selector == 0x0c and (mode == 0 or mode == 5 or mode == 6 or mode == 7)) or (selector == 0x13 and (mode == 3 or mode == 5 or mode == 8 or mode == 9))'
