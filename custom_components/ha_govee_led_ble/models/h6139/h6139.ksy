meta:
  id: h6139
  title: Govee H6139 BLE protocol
  endian: le
  imports:
    - ../../protocol/blocks/standard_commands
    - ../../protocol/blocks/early_commands
    - ../../protocol/blocks/standard_queries
    - ../../protocol/blocks/standard_status
    - ../../protocol/blocks/selectors
    - ../../protocol/blocks/whole_colour
    - ../../protocol/blocks/whole_music
    - ../../protocol/blocks/shared_values
    - ../../protocol/blocks/early_whole_colour
    - ../../protocol/blocks/command_ack
    - ../../protocol/blocks/upload
    - ../../protocol/blocks/a1_upload
    - ../../protocol/blocks/effect_bodies
doc: |
  Frames are 20 bytes, ending with the XOR of bytes 0 through 18. Each product
  type admits its own dialect and the model's rules pick the writes: the early
  one takes a brightness register, selector 0x02 colour with a temperature
  flag and selector 0x03 or 0x0e music; the later one takes percentage
  brightness, selector 0x0d colour and selector 0x13 music. Palette DIY travels
  as A1 uploads with a leading 0xfe, or as A3 uploads, before the DIY selector.
types:
  upload_body:
    doc: A reassembled upload, including its zero padding to whole frames.
    seq:
      - id: header
        type: upload::header
      - id: subtype
        type: u1
        enum: effect_bodies::upload_subtype
        valid:
          any-of:
            - effect_bodies::upload_subtype::palette_scene
            - effect_bodies::upload_subtype::palette_diy
            - effect_bodies::upload_subtype::music_body
      - id: body
        size-eos: true
        type:
          switch-on: subtype
          cases:
            'effect_bodies::upload_subtype::palette_scene': effect_bodies::palette_scene
            'effect_bodies::upload_subtype::palette_diy': effect_bodies::palette_diy
            'effect_bodies::upload_subtype::music_body': effect_bodies::music_body
  write:
    seq:
      - id: header
        type: u1
        valid:
          any-of: [0x33, 0xaa, 0xa3, 0xa1]
      - id: body
        size: 18
        type:
          switch-on: header
          cases:
            0x33: command_write
            0xaa: status_query
            0xa3: upload::frame_body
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
          any-of: [0xaa, 0x33, 0xa3, 0xa1]
      - id: body
        size: 18
        type:
          switch-on: header
          cases:
            0xaa: status_reply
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
      - id: body
        size: 17
        type:
          switch-on: opcode
          cases:
            'standard_commands::command_op::power': standard_commands::power_cmd
            'standard_commands::command_op::brightness': early_commands::brightness_register
            'standard_commands::command_op::multi': multi
  multi:
    seq:
      - id: sub
        type: u1
        valid:
          any-of: [0x02, 0x03, 0x04, 0x0a, 0x0d, 0x0e, 0x13]
      - id: sub_body
        size: 16
        type:
          switch-on: sub
          cases:
            0x02: early_whole_colour::colour
            0x03: whole_music::single_music
            0x04: selectors::scene_activate
            0x0a: selectors::diy_selector
            0x0d: whole_colour::colour
            0x0e: whole_music::styled_music(true)
            0x13: selectors::music_selector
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
  mode_reply:
    seq:
      - id: selector
        type: u1
        valid:
          any-of: [0x02, 0x03, 0x04, 0x0a, 0x0d, 0x0e, 0x13]
      - id: mode_body
        size: 16
        type:
          switch-on: selector
          cases:
            0x02: whole_colour::ambiguous_reply
            0x0d: whole_colour::ambiguous_reply
            0x04: standard_status::scene_mode
            0x0a: selectors::diy_selector
            0x03: single_music_reply
            0x0e: whole_music::styled_music(true)
            0x13: selectors::music_selector
    instances:
      mode:
        value: |
          selector == 0x02 or selector == 0x0d ? standard_status::colour_mode::whole_static :
          selector == 0x03 or selector == 0x0e or selector == 0x13 ? standard_status::colour_mode::music :
          selector == 0x04 ? standard_status::colour_mode::scene : standard_status::colour_mode::diy
  single_music_reply:
    doc: The only music mode, so its reply carries no mode code; it is dynamic, code 0.
    seq:
      - id: colour_flag
        type: u1
      - id: raw_sensitivity
        type: u1
      - id: rgb
        type: shared_values::rgb
        if: colour_flag != 0
      - id: unknown_tail
        size-eos: true
    instances:
      sensitivity:
        value: 'raw_sensitivity > 99 ? 99 : raw_sensitivity'
      mode_id:
        value: 0
  a1_upload_body:
    seq:
      - id: unknown_slot
        contents: [0xfe]
      - id: body
        size-eos: true
        type: effect_bodies::palette_diy
