meta:
  id: h6179
  title: Govee H6179 BLE protocol
  endian: le
  imports:
    - ../../protocol/blocks/standard_commands
    - ../../protocol/blocks/early_commands
    - ../../protocol/blocks/standard_queries
    - ../../protocol/blocks/standard_status
    - ../../protocol/blocks/lamp_reports
    - ../../protocol/blocks/selectors
    - ../../protocol/blocks/whole_colour
    - ../../protocol/blocks/whole_music
    - ../../protocol/blocks/command_ack
    - ../../protocol/blocks/a1_upload
    - ../../protocol/blocks/effect_bodies
    - ../../protocol/blocks/shared_values
doc: |
  Frames are 20 bytes, ending with the XOR of bytes 0 through 18.
  Brightness uses a register. Whole-light static colour uses selector 0x0d;
  mode replies also admit tag 0x02 with the same signed Kelvin layout.
  Music uses selector 0x0e. Palette DIY uses A1 command 0x02 uploads,
  with a leading 0xfe in the body, followed by the DIY selector.
types:
  upload_body:
    doc: A3 bodies are not admitted by this model.
    seq:
      - id: rejected
        type: u1
        valid:
          expr: false
  write:
    seq:
      - id: header
        type: u1
        valid:
          any-of: [0x33, 0xaa, 0xa1]
      - id: body
        size: 18
        type:
          switch-on: header
          cases:
            0x33: command_write
            0xaa: status_query
            0xa1: a1_upload::frame_body
      - id: checksum
        type: u1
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
          any-of: [0xaa, 0x33, 0xa1, 0xee]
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
  command_write:
    seq:
      - id: opcode
        type: u1
        enum: standard_commands::command_op
        valid:
          any-of:
            - standard_commands::command_op::power
            - standard_commands::command_op::brightness
            - standard_commands::command_op::multi
            - standard_commands::command_op::current_limit
      - id: body
        size: 17
        type:
          switch-on: opcode
          cases:
            'standard_commands::command_op::power': standard_commands::power_cmd
            'standard_commands::command_op::brightness': early_commands::brightness_register
            'standard_commands::command_op::multi': multi
            'standard_commands::command_op::current_limit': standard_commands::flag_cmd
  multi:
    seq:
      - id: sub
        type: u1
        valid:
          any-of: [0x04, 0x0a, 0x0d, 0x0e]
      - id: sub_body
        size: 16
        type:
          switch-on: sub
          cases:
            0x04: selectors::scene_activate
            0x0a: selectors::diy_selector
            0x0d: whole_colour::colour
            0x0e: whole_music::styled_music(false)
  status_query:
    seq:
      - id: domain
        type: u1
        enum: standard_queries::domain
        valid:
          any-of:
            - standard_queries::domain::power
            - standard_queries::domain::brightness
            - standard_queries::domain::colour_mode
            - standard_queries::domain::firmware
            - standard_queries::domain::hardware
            - standard_queries::domain::current_limit
      - id: body
        size: 17
        type:
          switch-on: domain
          cases:
            'standard_queries::domain::power': standard_queries::zero_body
            'standard_queries::domain::brightness': standard_queries::zero_body
            'standard_queries::domain::colour_mode': standard_queries::colour_mode_query_body
            'standard_queries::domain::firmware': standard_queries::zero_body
            'standard_queries::domain::hardware': standard_queries::hardware_query_body
            'standard_queries::domain::current_limit': standard_queries::zero_body
  status_reply:
    seq:
      - id: domain
        type: u1
        enum: standard_status::domain
        valid:
          any-of:
            - standard_status::domain::power
            - standard_status::domain::brightness
            - standard_status::domain::colour_mode
            - standard_status::domain::firmware
            - standard_status::domain::hardware
            - standard_status::domain::current_limit
      - id: body
        size: 17
        type:
          switch-on: domain
          cases:
            'standard_status::domain::power': standard_status::power_body
            'standard_status::domain::brightness': standard_status::brightness_body
            'standard_status::domain::colour_mode': mode_reply
            'standard_status::domain::firmware': standard_status::version_body
            'standard_status::domain::hardware': standard_status::device_info_body
            'standard_status::domain::current_limit': standard_status::current_limit_body
  mode_reply:
    seq:
      - id: selector
        type: u1
        valid:
          any-of: [0x02, 0x04, 0x0a, 0x0d, 0x0e]
      - id: mode_body
        size: 16
        type:
          switch-on: selector
          cases:
            0x02: whole_colour::ambiguous_reply
            0x0d: whole_colour::ambiguous_reply
            0x04: standard_status::scene_mode
            0x0a: selectors::diy_selector
            0x0e: music_reply
    instances:
      mode:
        value: |
          selector == 0x02 or selector == 0x0d ? standard_status::colour_mode::whole_static :
          selector == 0x0e ? standard_status::colour_mode::music :
          selector == 0x04 ? standard_status::colour_mode::scene : standard_status::colour_mode::diy
  music_reply:
    seq:
      - id: mode_id
        type: u1
      - id: sensitivity
        type: u1
      - id: style
        type: u1
        if: mode_id == 4
      - id: colour_flag
        type: u1
      - id: rgb
        type: shared_values::rgb
        if: colour_flag != 0
      - id: unknown_tail
        size-eos: true
  a1_upload_body:
    seq:
      - id: unknown_slot
        contents: [0xfe]
      - id: body
        size-eos: true
        type: effect_bodies::palette_diy
