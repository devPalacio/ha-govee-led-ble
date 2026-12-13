meta:
  id: h6022
  title: H6022 BLE protocol
  endian: le
  imports:
    - ../../protocol/blocks/compact_music
    - ../../protocol/blocks/standard_commands
    - ../../protocol/blocks/standard_queries
    - ../../protocol/blocks/standard_status
    - ../../protocol/blocks/whole_colour
    - ../../protocol/blocks/lamp_reports
    - ../../protocol/blocks/command_ack
    - ../../protocol/blocks/shared_values
    - ../../protocol/blocks/selectors
    - ../../protocol/blocks/upload
enums:
  command_op:
    0x01: power
    0x04: brightness
    0x05: multi
    0x30: night_schedule
  domain:
    0x01: power
    0x04: brightness
    0x05: colour_mode
    0x06: firmware
    0x07: hardware
    0x30: night_schedule
    0xa3: gradual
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
        enum: command_op
        valid:
          in-enum: true
      - id: body
        size: 17
        type:
          switch-on: opcode.to_i
          cases:
            0x01: standard_commands::power_cmd
            0x04: standard_commands::brightness_cmd
            0x05: mode
            0x30: night_schedule
  status_query:
    seq:
      - id: domain
        type: u1
        enum: domain
        valid:
          in-enum: true
      - id: body
        size: 17
        type:
          switch-on: domain.to_i
          cases:
            0x05: mode_query
            0x07: standard_queries::hardware_query_body
            _: standard_queries::zero_body
  mode_query:
    seq:
      - id: selector
        contents: [0x01]
      - id: zeros
        type: standard_queries::zero_body
  notify:
    params:
      - id: segment_count
        type: u1
      - id: segment_group_size
        type: u1
    seq:
      - id: header
        type: u1
        valid:
          any-of: [0xaa, 0x33, 0xa3, 0xee]
      - id: body
        size: 18
        type:
          switch-on: header
          cases:
            0xaa: status_reply
            0xee: lamp_reports
            _: command_ack::ack(header)
      - id: checksum
        type: u1
  status_reply:
    seq:
      - id: domain
        type: u1
        enum: domain
        valid:
          in-enum: true
      - id: body
        size: 17
        type:
          switch-on: domain
          cases:
            'domain::power': standard_status::power_body
            'domain::brightness': standard_status::brightness_body
            'domain::colour_mode': mode_reply
            'domain::firmware': standard_status::version_body
            'domain::hardware': standard_status::hardware_version_body
            'domain::gradual': standard_status::flag_body
            'domain::night_schedule': night_schedule
  mode_reply:
    seq:
      - id: mode
        type: u1
        enum: standard_status::colour_mode
        valid:
          any-of:
            - standard_status::colour_mode::whole_static
            - standard_status::colour_mode::scene
            - standard_status::colour_mode::music
            - standard_status::colour_mode::diy
      - id: mode_body
        size: 16
        type:
          switch-on: mode
          cases:
            'standard_status::colour_mode::whole_static': whole_reply
            'standard_status::colour_mode::scene': standard_status::scene_mode
            'standard_status::colour_mode::music': selectors::music_selector
            'standard_status::colour_mode::diy': selectors::diy_selector
  whole_reply:
    seq:
      - id: rgb
        type: shared_values::rgb
      - id: raw_kelvin
        type: s2be
      - id: companion
        type: shared_values::rgb
      - id: unknown_tail
        size-eos: true
    instances:
      kelvin:
        value: 'raw_kelvin <= 0 ? 0 : (raw_kelvin < 2200 ? 2200 : (raw_kelvin > 6500 ? 6500 : raw_kelvin))'
  mode:
    seq:
      - id: sub
        type: u1
        enum: standard_commands::multi_sub
        valid:
          any-of:
            - standard_commands::multi_sub::scene
            - standard_commands::multi_sub::whole_static
            - standard_commands::multi_sub::music
      - id: sub_body
        size: 16
        type:
          switch-on: sub.to_i
          cases:
            0x04: selectors::scene_activate
            0x0d: whole_colour::colour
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
