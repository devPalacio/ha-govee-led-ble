meta:
  id: h66a0
  title: Govee H66A0 BLE protocol
  endian: le
  imports:
  - ../../protocol/blocks/standard_commands
  - ../../protocol/blocks/standard_queries
  - ../../protocol/blocks/standard_status
  - ../../protocol/blocks/dreamview_module
  - ../../protocol/blocks/lamp_reports
  - ../../protocol/blocks/segment_page
  - ../../protocol/blocks/command_ack
  - ../../protocol/blocks/power_on
  - ../../protocol/blocks/video_settings
  - ../../protocol/blocks/selectors
  - ../../protocol/blocks/upload
  - ../../protocol/blocks/effect_bodies
  - ../../protocol/blocks/shared_values
doc: Twenty-byte frames carry four-record pages for fourteen logical sections.
enums:
  command_op:
    1: power
    4: brightness
    5: multi
    96: dreamview_module
    65: power_on_behaviour
    174: relative_brightness
    169: display_setting
    163: gradual
types:
  upload_body:
    seq:
    - id: header
      type: upload::header
    - id: subtype
      type: u1
      enum: effect_bodies::upload_subtype
      valid:
        any-of:
        - effect_bodies::upload_subtype::paint_diy
        - effect_bodies::upload_subtype::palette_diy
        - effect_bodies::upload_subtype::music_body
        - effect_bodies::upload_subtype::layered_effect
    - id: body
      size-eos: true
      type:
        switch-on: subtype
        cases:
          effect_bodies::upload_subtype::paint_diy: effect_bodies::paint_diy
          effect_bodies::upload_subtype::palette_diy: effect_bodies::palette_diy
          effect_bodies::upload_subtype::music_body: music_upload
          effect_bodies::upload_subtype::layered_effect: effect_bodies::layered_effect
  music_upload:
    instances:
      mode:
        pos: 0
        type: u1
    seq:
    - id: body
      type:
        switch-on: mode
        cases:
          132: palette_companion
          133: palette_companion
          85: palette_companion
          169: palette_companion
          120: palette_companion
          83: palette_companion
          _: effect_bodies::music_body
  palette_companion:
    seq:
    - id: mode
      type: u1
    - id: num_palette
      type: u1
      valid:
        min: 'mode == 120 ? 2 : 1'
        max: 8
    - id: palette
      type: shared_values::rgb
      repeat: expr
      repeat-expr: num_palette
    - id: beat_prefix
      contents: [1]
      if: mode == 169
    - id: setting
      type: u1
      if: mode == 85 or mode == 169 or mode == 83
      valid:
        max: 'mode == 169 ? 2 : 1'
    - id: padding
      type: u1
      valid: 0
      repeat: eos
  write:
    seq:
    - id: header
      type: u1
      valid:
        any-of:
        - 51
        - 170
        - 163
    - id: body
      size: 18
      type:
        switch-on: header
        cases:
          51: command_write
          163: upload::frame_body
          170: status_query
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
        any-of:
        - 170
        - 51
        - 238
        - 163
    - id: body
      size: 18
      type:
        switch-on: header
        cases:
          170: status_reply(segment_count, segment_group_size)
          238: lamp_reports
          _: command_ack::ack(header)
    - id: checksum
      type: u1
  command_write:
    seq:
    - id: opcode
      type: u1
      enum: command_op
      valid:
        in-enum: true
    - id: body
      size: 17
      type:
        switch-on: opcode
        cases:
          command_op::dreamview_module: dreamview_module::command
          command_op::power: standard_commands::power_cmd
          command_op::brightness: standard_commands::brightness_cmd
          command_op::multi: multi
          command_op::power_on_behaviour: power_on::setting
          command_op::relative_brightness: relative_brightness
          command_op::display_setting: display_setting
          command_op::gradual: standard_commands::flag_cmd
  relative_brightness:
    seq:
    - id: selector
      contents: [1, 4]
    - id: edges
      type: u1
      repeat: expr
      repeat-expr: 4
      valid:
        min: 1
        max: 100
    - id: retained_edge_pair
      size: 2
    - id: padding
      size-eos: true
  multi:
    seq:
    - id: sub
      type: u1
      enum: standard_commands::multi_sub
      valid:
        any-of:
        - standard_commands::multi_sub::static
        - standard_commands::multi_sub::video
        - standard_commands::multi_sub::diy
        - standard_commands::multi_sub::music
        - standard_commands::multi_sub::scene
    - id: sub_body
      size: 16
      type:
        switch-on: sub
        cases:
          standard_commands::multi_sub::static: standard_commands::static_cmd
          standard_commands::multi_sub::video: selectors::four_style_video_selector
          standard_commands::multi_sub::diy: selectors::diy_selector
          standard_commands::multi_sub::music: selectors::music_selector
          standard_commands::multi_sub::scene: selectors::scene_activate
  status_query:
    seq:
    - id: domain
      type: u1
      enum: standard_queries::domain
      valid:
        any-of:
        - standard_queries::domain::dreamview_module
        - standard_queries::domain::power
        - standard_queries::domain::brightness
        - standard_queries::domain::colour_mode
        - standard_queries::domain::firmware
        - standard_queries::domain::hardware
        - standard_queries::domain::wifi_firmware
        - standard_queries::domain::physical_ic_count
        - standard_queries::domain::power_on_behaviour
        - standard_queries::domain::relative_brightness
        - standard_queries::domain::display_setting
        - standard_queries::domain::gradual
        - standard_queries::domain::segments
        - standard_queries::domain::wifi_hardware
    - id: body
      size: 17
      type:
        switch-on: domain
        cases:
          standard_queries::domain::dreamview_module: dreamview_module::query
          standard_queries::domain::colour_mode: standard_queries::colour_mode_query_body
          standard_queries::domain::relative_brightness: video_settings::relative_brightness_query
          standard_queries::domain::display_setting: display_setting_query
          standard_queries::domain::hardware: standard_queries::hardware_query_body
          standard_queries::domain::power_on_behaviour: power_on::query_body
          standard_queries::domain::segments: standard_queries::segment_query_body(4)
          _: standard_queries::zero_body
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
        - standard_status::domain::dreamview_module
        - standard_status::domain::power
        - standard_status::domain::brightness
        - standard_status::domain::colour_mode
        - standard_status::domain::firmware
        - standard_status::domain::hardware
        - standard_status::domain::wifi_firmware
        - standard_status::domain::physical_ic_count
        - standard_status::domain::power_on_behaviour
        - standard_status::domain::relative_brightness
        - standard_status::domain::display_setting
        - standard_status::domain::gradual
        - standard_status::domain::segments
        - standard_status::domain::wifi_hardware
    - id: body
      size: 17
      type:
        switch-on: domain
        cases:
          standard_status::domain::power: standard_status::power_body
          standard_status::domain::brightness: standard_status::brightness_body
          standard_status::domain::dreamview_module: dreamview_module::reply
          standard_status::domain::colour_mode: colour_mode
          standard_status::domain::firmware: standard_status::version_body
          standard_status::domain::relative_brightness: relative_brightness
          standard_status::domain::display_setting: display_setting_state
          standard_status::domain::hardware: standard_status::hardware_version_body
          standard_status::domain::wifi_firmware: standard_status::version_body
          standard_status::domain::physical_ic_count: standard_status::physical_ic_count_body
          standard_status::domain::power_on_behaviour: power_on::reply_body
          standard_status::domain::gradual: standard_status::flag_body
          standard_status::domain::segments: segment_page(segment_count, segment_group_size,
            false)
          standard_status::domain::wifi_hardware: standard_status::version_body
  colour_mode:
    seq:
    - id: mode
      type: u1
      enum: standard_status::colour_mode
      valid:
        any-of:
        - standard_status::colour_mode::static
        - standard_status::colour_mode::scene
        - standard_status::colour_mode::diy
        - standard_status::colour_mode::music
        - standard_status::colour_mode::video
    - id: mode_body
      size: 16
      type:
        switch-on: mode
        cases:
          standard_status::colour_mode::static: standard_status::static_mode
          standard_status::colour_mode::scene: standard_status::scene_mode
          standard_status::colour_mode::diy: selectors::diy_selector
          standard_status::colour_mode::music: selectors::music_selector
          standard_status::colour_mode::video: video_state
  video_state:
    seq:
    - id: source
      type: s1
    - id: raw_picture_style
      type: s1
    - id: saturation
      type: s1
    - id: sound_effects
      type: s1
    - id: unknown_fixed
      type: u1
    - id: softness
      type: s1
    - id: unknown_tail
      size-eos: true
    instances:
      picture_style:
        value: 'raw_picture_style < 8 ? 8 : (raw_picture_style > 11 ? 11 : raw_picture_style)'
  display_setting:
    seq:
    - id: setting
      type: u1
      enum: video_settings::display_setting_id
      valid:
        any-of: [video_settings::display_setting_id::calibrate_white_balance, video_settings::display_setting_id::hdr_contrast, video_settings::display_setting_id::black_border, video_settings::display_setting_id::blank_screen]
    - id: len
      type: u1
      valid: 'setting == video_settings::display_setting_id::blank_screen ? 6 : (setting == video_settings::display_setting_id::hdr_contrast ? 2 : (setting == video_settings::display_setting_id::black_border ? 1 : 0))'
    - id: payload
      size: len
      type:
        switch-on: setting
        cases:
          video_settings::display_setting_id::hdr_contrast: video_settings::hdr_contrast
          video_settings::display_setting_id::blank_screen: video_settings::blank_screen
          video_settings::display_setting_id::black_border: video_settings::black_border
    - id: zeros
      type: u1
      valid: 0
      repeat: eos
  display_setting_query:
    seq:
    - id: setting
      type: u1
      enum: video_settings::display_setting_id
      valid:
        any-of: [video_settings::display_setting_id::white_balance_calibrated, video_settings::display_setting_id::hdr_contrast, video_settings::display_setting_id::black_border, video_settings::display_setting_id::blank_screen]
    - id: zeros
      type: u1
      valid: 0
      repeat: eos
  display_setting_state:
    seq:
    - id: setting
      type: u1
      enum: video_settings::display_setting_id
      valid:
        any-of: [video_settings::display_setting_id::white_balance_calibrated, video_settings::display_setting_id::hdr_contrast, video_settings::display_setting_id::black_border, video_settings::display_setting_id::blank_screen]
    - id: len
      type: u1
    - id: payload
      type:
        switch-on: setting
        cases:
          video_settings::display_setting_id::hdr_contrast: video_settings::hdr_contrast_state
          video_settings::display_setting_id::blank_screen: video_settings::blank_screen
          video_settings::display_setting_id::black_border: video_settings::black_border
          video_settings::display_setting_id::white_balance_calibrated: video_settings::calibration_state
    - id: unknown_tail
      size-eos: true
