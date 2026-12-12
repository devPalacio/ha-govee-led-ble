meta:
  id: haccumulation
  title: A test-only direct accumulation receiver
  imports:
    - /protocol/blocks/upload
    - /protocol/blocks/selectors
    - /protocol/blocks/accumulation
types:
  write:
    seq:
      - id: header
        type: u1
        valid:
          any-of: [0x33, 0xa3]
      - id: body
        size: _io.size - 2
        type:
          switch-on: header
          cases:
            0xa3: upload::frame_body
            0x33: command
      - id: checksum
        type: u1
  command:
    seq:
      - id: opcode
        contents: [0x05, 0x0a]
      - id: body
        type: selectors::diy_selector
  upload_body:
    seq:
      - id: header
        type: upload::header
      - id: subtype
        contents: [0x58]
      - id: body
        type: accumulation
      - id: padding
        type: u1
        valid: 0
        repeat: eos
