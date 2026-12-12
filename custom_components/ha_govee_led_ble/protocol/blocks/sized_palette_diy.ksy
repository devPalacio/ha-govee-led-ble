meta:
  id: sized_palette_diy
  title: Length-prefixed single-effect palette DIY body
  endian: le
  imports:
    - shared_values
seq:
  - id: len_body
    type: u2
    doc: Counts only the bytes after the length field.
  - id: variant
    type: u1
    valid:
      max: 9
  - id: direction
    type: u1
    if: has_direction
    valid:
      any-of: [0x0d, 0x0e]
  - id: speed
    type: u1
  - id: num_colours
    type: u1
    valid:
      expr: '_ >= 1 and len_body == 3 + (has_direction ? 1 : 0) + _ * 3'
  - id: colours
    type: shared_values::rgb
    repeat: expr
    repeat-expr: num_colours
instances:
  has_direction:
    value: variant == 4 or variant == 6 or variant == 7
