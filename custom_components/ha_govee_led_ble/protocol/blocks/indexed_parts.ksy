meta:
  id: indexed_parts
  title: Indexed part flags and packed light report
  bit-endian: be
doc: |
  A standalone 0xaa/0x36 reply carries one flag byte for each of three parts.
  An unsolicited 0xee/0x30 report packs whole-lamp power and the same three
  parts into one byte. Indices run from zero in both forms.
seq:
  - id: header
    contents: [0xaa, 0x36]
  - id: body
    type: flags
    size: 17
  - id: checksum
    type: u1
types:
  flags:
    seq:
      - id: parts
        type: flag
        repeat: expr
        repeat-expr: 3
      - id: unknown_tail
        size-eos: true
  flag:
    seq:
      - id: value
        type: u1
    instances:
      enabled:
        value: value == 1
  packed_report:
    seq:
      - id: header
        contents: [0xee, 0x30]
      - id: body
        size: 17
        type: packed_status
      - id: checksum
        type: u1
  packed_status:
    seq:
      - id: unknown_prefix
        type: u1
      - id: unknown_flags
        type: b4
      - id: part_2
        type: b1
      - id: part_1
        type: b1
      - id: part_0
        type: b1
      - id: is_on
        type: b1
      - id: unknown_tail
        size-eos: true
