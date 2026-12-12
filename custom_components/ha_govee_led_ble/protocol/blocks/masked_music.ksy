meta:
  id: masked_music
  title: Early RGBIC music selector
  imports:
    - shared_values
seq:
  - id: header
    contents: [0x33, 0x05, 0x11]
  - id: body
    size: 16
    type: music_selector
  - id: checksum
    type: u1
types:
  music_selector:
    seq:
      - id: mode_id
        type: u1
      - id: sensitivity
        type: u1
        valid:
          max: 99
      - id: style
        type: u1
        valid:
          max: 1
        if: mode_id == 17
      - id: has_fixed_colour
        type: u1
        valid:
          max: 1
      - id: rgb
        type: shared_values::rgb
        if: has_fixed_colour == 1
      - id: unknown_tail
        size-eos: true
