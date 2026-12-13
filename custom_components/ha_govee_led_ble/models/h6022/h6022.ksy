meta:
  id: h6022
  title: H6022 BLE protocol
  endian: le
  imports:
    - ../../protocol/blocks/compact_music
    - ../../protocol/blocks/standard_commands
    - ../../protocol/blocks/standard_queries
    - ../../protocol/blocks/selectors
    - ../../protocol/blocks/upload
types:
  upload_body:
    seq:
      - id: header
        type: upload::header
      - id: subtype
        type: u1
        valid: 0x41
      - id: body
        type: compact_music
  write:
    seq:
      - id: header
        type: u1
        valid:
          any-of: [0x33, 0xa3, 0xaa]
      - id: body
        size: 18
        type:
          switch-on: header
          cases:
            0x33: command
            0xa3: upload::frame_body
            0xaa: status_query
      - id: checksum
        type: u1
  command:
    seq:
      - id: opcode
        type: u1
        valid:
          any-of: [0x01, 0x04, 0x05, 0x30]
      - id: body
        size: 17
        type:
          switch-on: opcode
          cases:
            0x01: standard_commands::power_cmd
            0x04: standard_commands::brightness_cmd
            0x05: mode
            0x30: night_schedule
  status_query:
    seq:
      - id: domain
        type: u1
        valid:
          any-of: [0x01, 0x04, 0x05, 0x30, 0xa3]
      - id: body
        size: 17
        type:
          switch-on: domain
          cases:
            0x05: mode_query
            _: standard_queries::zero_body
  mode_query:
    seq:
      - id: selector
        contents: [0x01]
      - id: zeros
        type: standard_queries::zero_body
  mode:
    seq:
      - id: selector
        type: u1
        valid:
          any-of: [0x04, 0x13]
      - id: body
        size: 16
        type:
          switch-on: selector
          cases:
            0x04: selectors::scene_activate
            0x13: music_selector
  music_selector:
    seq:
      - id: mode
        type: u1
        enum: compact_music::mode_code
        valid:
          in-enum: true
      - id: sensitivity
        type: u1
        valid:
          max: 99
  night_schedule:
    doc: Command and reply payload for register 0x30.
    seq:
      - id: enabled
        type: u1
        valid:
          max: 1
      - id: start_hour
        type: u1
        valid:
          max: 23
      - id: start_minute
        type: u1
        valid:
          max: 59
      - id: end_hour
        type: u1
        valid:
          max: 23
      - id: end_minute
        type: u1
        valid:
          max: 59
      - id: progress
        type: u1
      - id: brightness
        type: u1
