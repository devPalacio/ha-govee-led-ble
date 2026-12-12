meta:
  id: plain_music
  title: Early whole-device music without a fixed-colour flag
  imports:
    - shared_values
seq:
  - id: header
    contents: [0x33, 0x05, 0x01]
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
        valid:
          max: 3
      - id: sensitivity
        type: u1
        valid:
          max: 99
      - id: rgb
        type: shared_values::rgb
        if: mode_id == 1 or mode_id == 2
      - id: unknown_tail
        size-eos: true
