meta:
  id: counted_palette_music
  title: Counted-palette music body
  endian: le
  imports:
    - shared_values
seq:
  - id: mode
    type: u1
  - id: num_palette
    type: u1
  - id: palette
    type: shared_values::rgb
    repeat: expr
    repeat-expr: num_palette
  - id: parameters
    type: u1
    repeat: eos
