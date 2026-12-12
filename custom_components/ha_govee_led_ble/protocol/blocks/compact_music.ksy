meta:
  id: compact_music
  title: Counted palette music with compact mode parameters
  endian: le
  imports:
    - shared_values
seq:
  - id: mode
    type: u1
    enum: mode_code
    valid:
      in-enum: true
  - id: num_palette
    type: u1
  - id: palette
    type: shared_values::rgb
    repeat: expr
    repeat-expr: num_palette
  - id: tail
    type:
      switch-on: mode
      cases:
        'mode_code::style_a': style_tail
        'mode_code::style_b': style_tail
        'mode_code::gradient_a': gradient_tail
        'mode_code::gradient_b': gradient_tail
        'mode_code::directional_a': directional_tail
        'mode_code::directional_b': directional_tail
        'mode_code::companion': companion_tail
        'mode_code::direction': direction_tail
  - id: padding
    type: u1
    valid: 0
    repeat: eos
types:
  style_tail:
    seq:
      - id: style
        type: u1
        valid:
          any-of: [0, 1]
      - id: reserved
        contents: [0]
  gradient_tail:
    seq:
      - id: gradient
        type: u1
        valid:
          any-of: [0, 1]
      - id: reserved
        contents: [0]
  directional_tail:
    seq:
      - id: gradient
        type: u1
        valid:
          any-of: [0, 1]
      - id: direction
        type: u1
        valid:
          any-of: [0, 1]
      - id: reserved
        contents: [0]
  companion_tail:
    seq:
      - id: gradient
        type: u1
        valid:
          any-of: [0, 1]
      - id: companion
        type: u1
  direction_tail:
    seq:
      - id: direction
        type: u1
        valid:
          any-of: [0, 1]
enums:
  mode_code:
    0x39: style_a
    0x38: style_b
    0x54: gradient_a
    0x55: gradient_b
    0x63: directional_a
    0x64: directional_b
    0x33: companion
    0x65: direction
