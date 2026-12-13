meta:
  id: h6053
  title: Govee H6053 BLE protocol
  endian: le
  imports:
    - ../../protocol/blocks/standard_commands
    - ../../protocol/blocks/standard_queries
    - ../../protocol/blocks/standard_status
    - ../../protocol/blocks/paired_colour
    - ../../protocol/blocks/paired_music
    - ../../protocol/blocks/parts
    - ../../protocol/blocks/early_commands
    - ../../protocol/blocks/segment_page
    - ../../protocol/blocks/selectors
    - ../../protocol/blocks/lamp_reports
    - ../../protocol/blocks/command_ack
    - ../../protocol/blocks/upload
    - ../../protocol/blocks/a1_upload
    - ../../protocol/blocks/effect_bodies
doc: |
  Twenty-byte frames with the XOR of bytes 0 through 18 at the end.
  Two paired colours and twelve-section static colours share this schema;
  the resolved identity chooses their commands, reads and confirmation.
  Stock layered scenes and music companions use A3 uploads, while normal
  palette effects use A1 or A3 according to the advertised protocol.
types:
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
          any-of: [0xaa, 0x33, 0xa3, 0xa1, 0xee]
      - id: body
        size: 18
        type:
          switch-on: header
          cases:
            0xaa: status_reply(segment_count, segment_group_size)
            0xee: report
            _: command_ack::ack(header)
      - id: checksum
        type: u1
  command_write:
    seq:
      - id: opcode
        type: u1
        enum: command_op
        valid:
          any-of:
            - command_op::power
            - command_op::brightness
            - command_op::multi
            - command_op::combined_enable
            - command_op::swap
      - id: body
        size: 17
        type:
          switch-on: opcode
          cases:
            'command_op::power': standard_commands::power_cmd
            'command_op::brightness': early_commands::brightness_register
            'command_op::multi': multi
            'command_op::combined_enable': parts::combined
            'command_op::swap': parts::empty
  multi:
    seq:
      - id: sub
        type: u1
        enum: standard_commands::multi_sub
        valid:
          any-of:
            - standard_commands::multi_sub::scene
            - standard_commands::multi_sub::diy
            - standard_commands::multi_sub::early_music
            - standard_commands::multi_sub::whole_static
            - standard_commands::multi_sub::music
            - standard_commands::multi_sub::static
      - id: sub_body
        size: 16
        type:
          switch-on: sub
          cases:
            'standard_commands::multi_sub::scene': selectors::scene_activate
            'standard_commands::multi_sub::diy': selectors::diy_selector
            'standard_commands::multi_sub::early_music': paired_music::music_write(sub.to_i)
            'standard_commands::multi_sub::whole_static': paired_colour::colour_write
            'standard_commands::multi_sub::music': paired_music::music_write(sub.to_i)
            'standard_commands::multi_sub::static': standard_commands::static_cmd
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
            - standard_queries::domain::parts
            - standard_queries::domain::segments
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
            'standard_queries::domain::parts': standard_queries::zero_body
            'standard_queries::domain::segments': standard_queries::segment_query_body(3)
  status_reply:
    params:
      - id: segment_count
        type: u1
      - id: segment_group_size
        type: u1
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
            - standard_status::domain::parts
            - standard_status::domain::segments
      - id: body
        size: 17
        type:
          switch-on: domain
          cases:
            'standard_status::domain::power': standard_status::power_body
            'standard_status::domain::brightness': standard_status::brightness_body
            'standard_status::domain::colour_mode': colour_mode
            'standard_status::domain::firmware': standard_status::version_body
            'standard_status::domain::hardware': standard_status::hardware_version_body
            'standard_status::domain::parts': standard_status::parts_body
            'standard_status::domain::segments': segment_page(segment_count, segment_group_size, false)
  colour_mode:
    seq:
      - id: mode
        type: u1
        enum: standard_status::colour_mode
      - id: mode_body
        size: 16
        type:
          switch-on: mode
          cases:
            'standard_status::colour_mode::whole_static': paired_colour::ambiguous_reply
            'standard_status::colour_mode::static': paired_colour::segmented_reply
            'standard_status::colour_mode::early_music': music_mode
            'standard_status::colour_mode::music': music_mode
            'standard_status::colour_mode::scene': standard_status::scene_mode
            'standard_status::colour_mode::diy': selectors::diy_selector
  music_mode:
    seq:
      - id: mode_id
        type: u1
      - id: unknown_tail
        size-eos: true
  report:
    seq:
      - id: report
        type: u1
        enum: report_kind
        valid:
          any-of: [report_kind::brightness, report_kind::diagnostic]
      - id: body
        size-eos: true
        type:
          switch-on: report
          cases:
            'report_kind::brightness': lamp_reports::brightness
            'report_kind::diagnostic': diagnostic
  diagnostic:
    seq:
      - id: unknown_status
        size: 10
      - id: unknown_tail
        size-eos: true
  upload_body:
    seq:
      - id: header
        type: upload::header
      - id: subtype
        type: u1
        enum: effect_bodies::upload_subtype
        valid:
          any-of:
            - effect_bodies::upload_subtype::layered_effect
            - effect_bodies::upload_subtype::palette_diy
            - effect_bodies::upload_subtype::music_body
      - id: body
        size-eos: true
        type:
          switch-on: subtype
          cases:
            'effect_bodies::upload_subtype::layered_effect': effect_bodies::layered_effect
            'effect_bodies::upload_subtype::palette_diy': effect_bodies::palette_diy
            'effect_bodies::upload_subtype::music_body': effect_bodies::music_body
  a1_upload_body:
    seq:
      - id: unknown_slot
        contents: [0xfe]
      - id: body
        size-eos: true
        type: effect_bodies::palette_diy
enums:
  report_kind:
    0x20: brightness
    0x40: diagnostic
  command_op:
    0x01: power
    0x04: brightness
    0x05: multi
    0x33: combined_enable
    0x34: swap
