"""CLI entrypoint for `fx3_firmware_lab` clean-room container, HAITA/BK4, and .uxc/LDEC audits."""

from __future__ import annotations

import sys

sys.dont_write_bytecode = True

import argparse
import json
import math
from pathlib import Path
import subprocess
from typing import Dict, Optional, Sequence

from .assignable_zoom_ciz_and_fn_auditor import (
    analyze_assignable_zoom_ciz_and_fn,
    assignable_zoom_ciz_and_fn_report_to_dict,
)
from .audio_tc_hdmi_sdi_routing_auditor import (
    analyze_audio_tc_hdmi_sdi_routing,
    audio_tc_hdmi_sdi_routing_report_to_dict,
)
from .c2pa_lens_shading_and_mc_fleet_auditor import (
    analyze_c2pa_lens_shading_and_mc_fleet,
    c2pa_lens_shading_and_mc_fleet_report_to_dict,
)
from .cube_lut_and_rtmd_verifier import (
    analyze_cube_lut_and_rtmd,
    cube_lut_and_rtmd_report_to_dict,
)
from .emount_af_breathing_and_ibis_auditor import (
    analyze_emount_af_breathing_and_ibis,
    emount_af_breathing_and_ibis_report_to_dict,
)
from .falsecolor_lpcm_tc_ub_auditor import (
    analyze_falsecolor_lpcm_tc_ub,
    falsecolor_lpcm_tc_ub_report_to_dict,
)
from .global_xdb_and_menu_tree_auditor import (
    analyze_global_xdb_and_menu_tree,
    global_xdb_and_menu_tree_report_to_dict,
)
from .haita_bk4_feature_analyzer import (
    analyze_haita_and_bk4_features,
    haita_report_to_dict,
)
from .hdr_hlg_bt2100_and_display_assist_auditor import (
    analyze_hdr_hlg_bt2100_and_display_assist,
    hdr_hlg_bt2100_and_display_assist_report_to_dict,
)
from .hdmi_raw_prores_breathing_and_mishoe_clock_auditor import (
    analyze_hdmi_raw_prores_breathing_and_mishoe_clock,
    hdmi_raw_prores_breathing_and_mishoe_clock_report_to_dict,
)
from .interval_cache_and_ftp_auditor import (
    analyze_interval_cache_and_ftp,
    interval_cache_and_ftp_report_to_dict,
)
from .lut3d_cube_tetrahedral_and_sdi_hdmi_auditor import (
    analyze_lut3d_cube_tetrahedral_and_sdi_hdmi,
    lut3d_cube_tetrahedral_and_sdi_hdmi_report_to_dict,
)
from .metadata_gyro_catalyst_and_anamorphic_auditor import (
    analyze_metadata_gyro_catalyst_and_anamorphic,
    metadata_gyro_catalyst_and_anamorphic_report_to_dict,
)
from .mxf_mp4_essence_ptpv2_and_tally_umd_auditor import (
    analyze_mxf_mp4_essence_ptpv2_and_tally_umd,
    mxf_mp4_essence_ptpv2_and_tally_umd_report_to_dict,
)
from .playback_shotmark_and_ae_auditor import (
    analyze_playback_shotmark_and_ae,
    playback_shotmark_and_ae_report_to_dict,
)
from .proxy_clipname_and_sidecar_auditor import (
    analyze_proxy_clipname_and_sidecar,
    proxy_clipname_and_sidecar_report_to_dict,
)
from .realhw_big6_noend_camset_slot1_and_vmcbncm1_auditor import (
    analyze_realhw_big6_noend_camset_slot1_and_vmcbncm1,
    realhw_big6_noend_camset_slot1_and_vmcbncm1_report_to_dict,
)
from .realhw_desqueeze_165x_focusmap_simult_and_shocklesswb_auditor import (
    analyze_realhw_desqueeze_165x_focusmap_simult_and_shocklesswb,
    realhw_desqueeze_165x_focusmap_simult_and_shocklesswb_report_to_dict,
)
from .realhw_cp_rtos_and_backup_bin_auditor import (
    analyze_realhw_cp_rtos_and_backup_bin,
    realhw_cp_rtos_and_backup_bin_report_to_dict,
)
from .realhw_emount_info3d_breathing_02cf0232_auditor import (
    analyze_realhw_emount_info3d_breathing_02cf0232,
    realhw_emount_info3d_breathing_02cf0232_report_to_dict,
)
from .realhw_fan_pwm_shutter_angle_and_lut_601_702_split_auditor import (
    analyze_realhw_fan_pwm_shutter_angle_and_lut_601_702_split,
    realhw_fan_pwm_shutter_angle_and_lut_601_702_split_report_to_dict,
)
from .realhw_filesettings_shotmark_tcregen_and_reclamp_auditor import (
    analyze_realhw_filesettings_shotmark_tcregen_and_reclamp,
    realhw_filesettings_shotmark_tcregen_and_reclamp_report_to_dict,
)
from .realhw_fx3_vs_fx3a_and_xlrh1_mishoe_auditor import (
    analyze_realhw_fx3_vs_fx3a_and_xlrh1_mishoe,
    realhw_fx3_vs_fx3a_and_xlrh1_mishoe_report_to_dict,
)
from .realhw_hdmi_braw_wpa3_702_delta_auditor import (
    analyze_realhw_hdmi_braw_wpa3_702_delta,
    realhw_hdmi_braw_wpa3_702_delta_report_to_dict,
)
from .realhw_hdmi_log1080_proxy_vault_and_focusmag_brightmon_auditor import (
    analyze_realhw_hdmi_log1080_proxy_vault_and_focusmag_brightmon,
    realhw_hdmi_log1080_proxy_vault_and_focusmag_brightmon_report_to_dict,
)
from .realhw_lens_ibis_audio_hdmi_peripheral_bridge_auditor import (
    analyze_realhw_lens_ibis_audio_hdmi_peripheral_bridge,
    realhw_lens_ibis_audio_hdmi_peripheral_bridge_report_to_dict,
)
from .realhw_mpr_dmm_rec_pipeline_bridge_auditor import (
    analyze_realhw_mpr_dmm_rec_pipeline_bridge,
    realhw_mpr_dmm_rec_pipeline_bridge_report_to_dict,
)
from .realhw_nouvc_dcc1_pd_lut_path_cineei_auditor import (
    analyze_realhw_nouvc_dcc1_pd_lut_path_cineei,
    realhw_nouvc_dcc1_pd_lut_path_cineei_report_to_dict,
)
from .realhw_physical_controls_tally_fan_and_power_auditor import (
    analyze_realhw_physical_controls_tally_fan_and_power,
    realhw_physical_controls_tally_fan_and_power_report_to_dict,
)
from .realhw_imx510_cmos_dualbase_iso_lut_color_pipeline_auditor import (
    analyze_realhw_imx510_cmos_dualbase_iso_lut_color_pipeline,
    realhw_imx510_cmos_dualbase_iso_lut_color_pipeline_report_to_dict,
)
from .realhw_cfexpress_sdxc_exfat_rsv_and_ufu_coexistence_auditor import (
    analyze_realhw_cfexpress_sdxc_exfat_rsv_and_ufu_coexistence,
    realhw_cfexpress_sdxc_exfat_rsv_and_ufu_coexistence_report_to_dict,
)
from .realhw_cxd90057_cxd90058_sabin_codec_auditor import (
    analyze_realhw_cxd90057_cxd90058_sabin_codec,
    realhw_cxd90057_cxd90058_sabin_codec_report_to_dict,
)
from .realhw_c2pa_cert_vmcbncm1_tc_and_gyro_meta_auditor import (
    analyze_realhw_c2pa_cert_vmcbncm1_tc_and_gyro_meta,
    realhw_c2pa_cert_vmcbncm1_tc_and_gyro_meta_report_to_dict,
)
from .realhw_wbi2_hibdrv_hibernation_isolation_auditor import (
    analyze_realhw_wbi2_hibdrv_hibernation_isolation,
    realhw_wbi2_hibdrv_hibernation_isolation_report_to_dict,
)
from .realhw_wifi_bt_usb_uvc_network_bridge_auditor import (
    analyze_realhw_wifi_bt_usb_uvc_network_bridge,
    realhw_wifi_bt_usb_uvc_network_bridge_report_to_dict,
)
from .sensor_codec_compatibility_analyzer import (
    analyze_sensor_and_codec_compatibility,
    sensor_codec_report_to_dict,
)
from .recording_media_auditor import audit_recording_media
from .shutter_ecs_sq_and_tally_auditor import (
    analyze_shutter_ecs_sq_and_tally,
    shutter_ecs_sq_and_tally_report_to_dict,
)
from .usb_uvc_uac_srt_and_crsdk_ptp_auditor import (
    analyze_usb_uvc_uac_srt_and_crsdk_ptp,
    usb_uvc_uac_srt_and_crsdk_ptp_report_to_dict,
)
from .ufu_container_auditor import audit_ufu_suite
from .uxc_ldec_inspector import inspect_uxc_and_ldec, uxc_report_to_dict
from .uxc_multilang_and_font_verifier import (
    multilang_report_to_dict,
    verify_multilang_and_fonts,
)
from .vp_ledwall_ecs_freed_and_artnet_auditor import (
    analyze_vp_ledwall_ecs_freed_and_artnet,
    vp_ledwall_ecs_freed_and_artnet_report_to_dict,
)
from .wbi_hibdrv_and_elf_abi_differ import (
    analyze_wbi_hibdrv_and_elf_abi,
    wbi_hibdrv_and_elf_abi_report_to_dict,
)
from .wb_color_matrix_and_look_auditor import (
    analyze_wb_color_matrix_and_look,
    wb_color_matrix_and_look_report_to_dict,
)
from .xavc_hevc_intra_aces_idt_and_fz100_auditor import (
    analyze_xavc_hevc_intra_aces_idt_and_fz100,
    xavc_hevc_intra_aces_idt_and_fz100_report_to_dict,
)


def run_audit_all(*, clean_room: bool = False) -> Dict[str, object]:
    """Run all forty-five clean-room auditors and return a deterministic JSON-serializable summary."""
    ufu = audit_ufu_suite()
    haita = haita_report_to_dict(analyze_haita_and_bk4_features(clean_room=clean_room))
    uxc = uxc_report_to_dict(inspect_uxc_and_ldec(clean_room=clean_room))
    multilang = multilang_report_to_dict(verify_multilang_and_fonts(clean_room=clean_room))
    sensor_codec = sensor_codec_report_to_dict(
        analyze_sensor_and_codec_compatibility(clean_room=clean_room)
    )
    lut_rtmd = cube_lut_and_rtmd_report_to_dict(
        analyze_cube_lut_and_rtmd(clean_room=clean_room)
    )
    wbi_elf = wbi_hibdrv_and_elf_abi_report_to_dict(
        analyze_wbi_hibdrv_and_elf_abi(clean_room=clean_room)
    )
    xdb_menu = global_xdb_and_menu_tree_report_to_dict(
        analyze_global_xdb_and_menu_tree(clean_room=clean_room)
    )
    audio_tc_hdmi = audio_tc_hdmi_sdi_routing_report_to_dict(
        analyze_audio_tc_hdmi_sdi_routing(clean_room=clean_room)
    )
    emount_af_ibis = emount_af_breathing_and_ibis_report_to_dict(
        analyze_emount_af_breathing_and_ibis(clean_room=clean_room)
    )
    shutter_ecs_sq_tally = shutter_ecs_sq_and_tally_report_to_dict(
        analyze_shutter_ecs_sq_and_tally(clean_room=clean_room)
    )
    wb_color_look = wb_color_matrix_and_look_report_to_dict(
        analyze_wb_color_matrix_and_look(clean_room=clean_room)
    )
    proxy_clipname_sidecar = proxy_clipname_and_sidecar_report_to_dict(
        analyze_proxy_clipname_and_sidecar(clean_room=clean_room)
    )
    assignable_zoom_ciz_fn = assignable_zoom_ciz_and_fn_report_to_dict(
        analyze_assignable_zoom_ciz_and_fn(clean_room=clean_room)
    )
    falsecolor_lpcm_tc_ub = falsecolor_lpcm_tc_ub_report_to_dict(
        analyze_falsecolor_lpcm_tc_ub(clean_room=clean_room)
    )
    playback_shotmark_ae = playback_shotmark_and_ae_report_to_dict(
        analyze_playback_shotmark_and_ae(clean_room=clean_room)
    )
    gyroflow_anamorphic_ibis = metadata_gyro_catalyst_and_anamorphic_report_to_dict(
        analyze_metadata_gyro_catalyst_and_anamorphic(clean_room=clean_room)
    )
    interval_cache_ftp = interval_cache_and_ftp_report_to_dict(
        analyze_interval_cache_and_ftp(clean_room=clean_room)
    )
    lut3d_sdi_hdmi = lut3d_cube_tetrahedral_and_sdi_hdmi_report_to_dict(
        analyze_lut3d_cube_tetrahedral_and_sdi_hdmi(clean_room=clean_room)
    )
    c2pa_shading_mc = c2pa_lens_shading_and_mc_fleet_report_to_dict(
        analyze_c2pa_lens_shading_and_mc_fleet(clean_room=clean_room)
    )
    hdr_hlg_assist = hdr_hlg_bt2100_and_display_assist_report_to_dict(
        analyze_hdr_hlg_bt2100_and_display_assist(clean_room=clean_room)
    )
    proresraw_breathing_mishoe = hdmi_raw_prores_breathing_and_mishoe_clock_report_to_dict(
        analyze_hdmi_raw_prores_breathing_and_mishoe_clock(clean_room=clean_room)
    )
    uvc_srt_crsdk = usb_uvc_uac_srt_and_crsdk_ptp_report_to_dict(
        analyze_usb_uvc_uac_srt_and_crsdk_ptp(clean_room=clean_room)
    )
    mxf_mp4_tally = mxf_mp4_essence_ptpv2_and_tally_umd_report_to_dict(
        analyze_mxf_mp4_essence_ptpv2_and_tally_umd(clean_room=clean_room)
    )
    vp_ledwall_freed = vp_ledwall_ecs_freed_and_artnet_report_to_dict(
        analyze_vp_ledwall_ecs_freed_and_artnet(clean_room=clean_room)
    )
    xavc_hevc_aces_fz100 = xavc_hevc_intra_aces_idt_and_fz100_report_to_dict(
        analyze_xavc_hevc_intra_aces_idt_and_fz100(clean_room=clean_room)
    )
    realhw_cp_backup = realhw_cp_rtos_and_backup_bin_report_to_dict(
        analyze_realhw_cp_rtos_and_backup_bin(clean_room=clean_room)
    )
    realhw_mpr_dmm_bridge = realhw_mpr_dmm_rec_pipeline_bridge_report_to_dict(
        analyze_realhw_mpr_dmm_rec_pipeline_bridge(clean_room=clean_room)
    )
    realhw_peripheral_bridge = realhw_lens_ibis_audio_hdmi_peripheral_bridge_report_to_dict(
        analyze_realhw_lens_ibis_audio_hdmi_peripheral_bridge(clean_room=clean_room)
    )
    realhw_controls_fan_power = realhw_physical_controls_tally_fan_and_power_report_to_dict(
        analyze_realhw_physical_controls_tally_fan_and_power(clean_room=clean_room)
    )
    realhw_network_usb_bridge = realhw_wifi_bt_usb_uvc_network_bridge_report_to_dict(
        analyze_realhw_wifi_bt_usb_uvc_network_bridge(clean_room=clean_room)
    )
    realhw_imx510_color = realhw_imx510_cmos_dualbase_iso_lut_color_pipeline_report_to_dict(
        analyze_realhw_imx510_cmos_dualbase_iso_lut_color_pipeline(clean_room=clean_room)
    )
    realhw_cfexpress_sdxc_ufu = realhw_cfexpress_sdxc_exfat_rsv_and_ufu_coexistence_report_to_dict(
        analyze_realhw_cfexpress_sdxc_exfat_rsv_and_ufu_coexistence(clean_room=clean_room)
    )
    realhw_cxd90057_cxd90058_sabin = realhw_cxd90057_cxd90058_sabin_codec_report_to_dict(
        analyze_realhw_cxd90057_cxd90058_sabin_codec(clean_room=clean_room)
    )
    realhw_c2pa_tc_gyro = realhw_c2pa_cert_vmcbncm1_tc_and_gyro_meta_report_to_dict(
        analyze_realhw_c2pa_cert_vmcbncm1_tc_and_gyro_meta(clean_room=clean_room)
    )
    realhw_wbi2_hibdrv = realhw_wbi2_hibdrv_hibernation_isolation_report_to_dict(
        analyze_realhw_wbi2_hibdrv_hibernation_isolation(clean_room=clean_room)
    )
    realhw_hdmi_braw_wpa3_702_delta = realhw_hdmi_braw_wpa3_702_delta_report_to_dict(
        analyze_realhw_hdmi_braw_wpa3_702_delta(clean_room=clean_room)
    )
    realhw_emount_info3d_breathing_02cf0232 = realhw_emount_info3d_breathing_02cf0232_report_to_dict(
        analyze_realhw_emount_info3d_breathing_02cf0232(clean_room=clean_room)
    )
    realhw_fx3_vs_fx3a_and_xlrh1_mishoe = realhw_fx3_vs_fx3a_and_xlrh1_mishoe_report_to_dict(
        analyze_realhw_fx3_vs_fx3a_and_xlrh1_mishoe(clean_room=clean_room)
    )
    realhw_nouvc_dcc1_lut_cineei = realhw_nouvc_dcc1_pd_lut_path_cineei_report_to_dict(
        analyze_realhw_nouvc_dcc1_pd_lut_path_cineei(clean_room=clean_room)
    )
    realhw_fan_pwm_shutter_lut_split = (
        realhw_fan_pwm_shutter_angle_and_lut_601_702_split_report_to_dict(
            analyze_realhw_fan_pwm_shutter_angle_and_lut_601_702_split(clean_room=clean_room)
        )
    )
    realhw_big6_noend_camset_vmcbncm1 = (
        realhw_big6_noend_camset_slot1_and_vmcbncm1_report_to_dict(
            analyze_realhw_big6_noend_camset_slot1_and_vmcbncm1(clean_room=clean_room)
        )
    )
    realhw_desqueeze_focusmap_shocklesswb = (
        realhw_desqueeze_165x_focusmap_simult_and_shocklesswb_report_to_dict(
            analyze_realhw_desqueeze_165x_focusmap_simult_and_shocklesswb(
                clean_room=clean_room
            )
        )
    )
    realhw_hdmi_log1080_proxy_focusmag_brightmon = (
        realhw_hdmi_log1080_proxy_vault_and_focusmag_brightmon_report_to_dict(
            analyze_realhw_hdmi_log1080_proxy_vault_and_focusmag_brightmon(
                clean_room=clean_room
            )
        )
    )
    realhw_filesettings_shotmark_tcregen_reclamp = (
        realhw_filesettings_shotmark_tcregen_and_reclamp_report_to_dict(
            analyze_realhw_filesettings_shotmark_tcregen_and_reclamp(
                clean_room=clean_room
            )
        )
    )

    all_passed = bool(
        ufu.get("all_checks_passed")
        and haita.get("all_checks_passed")
        and uxc.get("all_checks_passed")
        and multilang.get("all_checks_passed")
        and sensor_codec.get("all_checks_passed")
        and lut_rtmd.get("all_checks_passed")
        and wbi_elf.get("all_checks_passed")
        and xdb_menu.get("all_checks_passed")
        and audio_tc_hdmi.get("all_checks_passed")
        and emount_af_ibis.get("all_checks_passed")
        and shutter_ecs_sq_tally.get("all_checks_passed")
        and wb_color_look.get("all_checks_passed")
        and proxy_clipname_sidecar.get("all_checks_passed")
        and assignable_zoom_ciz_fn.get("all_checks_passed")
        and falsecolor_lpcm_tc_ub.get("all_checks_passed")
        and playback_shotmark_ae.get("all_checks_passed")
        and gyroflow_anamorphic_ibis.get("all_checks_passed")
        and interval_cache_ftp.get("all_checks_passed")
        and lut3d_sdi_hdmi.get("all_checks_passed")
        and c2pa_shading_mc.get("all_checks_passed")
        and hdr_hlg_assist.get("all_checks_passed")
        and proresraw_breathing_mishoe.get("all_checks_passed")
        and uvc_srt_crsdk.get("all_checks_passed")
        and mxf_mp4_tally.get("all_checks_passed")
        and vp_ledwall_freed.get("all_checks_passed")
        and xavc_hevc_aces_fz100.get("all_checks_passed")
        and realhw_cp_backup.get("all_checks_passed")
        and realhw_mpr_dmm_bridge.get("all_checks_passed")
        and realhw_peripheral_bridge.get("all_checks_passed")
        and realhw_controls_fan_power.get("all_checks_passed")
        and realhw_network_usb_bridge.get("all_checks_passed")
        and realhw_imx510_color.get("all_checks_passed")
        and realhw_cfexpress_sdxc_ufu.get("all_checks_passed")
        and realhw_cxd90057_cxd90058_sabin.get("all_checks_passed")
        and realhw_c2pa_tc_gyro.get("all_checks_passed")
        and realhw_wbi2_hibdrv.get("all_checks_passed")
        and realhw_hdmi_braw_wpa3_702_delta.get("all_checks_passed")
        and realhw_emount_info3d_breathing_02cf0232.get("all_checks_passed")
        and realhw_fx3_vs_fx3a_and_xlrh1_mishoe.get("all_checks_passed")
        and realhw_nouvc_dcc1_lut_cineei.get("all_checks_passed")
        and realhw_fan_pwm_shutter_lut_split.get("all_checks_passed")
        and realhw_big6_noend_camset_vmcbncm1.get("all_checks_passed")
        and realhw_desqueeze_focusmap_shocklesswb.get("all_checks_passed")
        and realhw_hdmi_log1080_proxy_focusmag_brightmon.get("all_checks_passed")
        and realhw_filesettings_shotmark_tcregen_reclamp.get("all_checks_passed")
    )
    return {
        "schema_version": "1.0.0",
        "all_checks_passed": all_passed,
        "clean_room_forced": clean_room,
        "keyless_byof_compliant": True,
        "hardware_ldec_required": False,
        "ufu_container_audit": ufu,
        "haita_bk4_feature_audit": haita,
        "uxc_ldec_asset_audit": uxc,
        "uxc_multilang_and_font_audit": multilang,
        "sensor_codec_compatibility_audit": sensor_codec,
        "cube_lut_and_rtmd_audit": lut_rtmd,
        "wbi_hibdrv_and_elf_abi_audit": wbi_elf,
        "global_xdb_and_menu_tree_audit": xdb_menu,
        "audio_tc_hdmi_sdi_routing_audit": audio_tc_hdmi,
        "emount_af_breathing_and_ibis_audit": emount_af_ibis,
        "shutter_ecs_sq_and_tally_audit": shutter_ecs_sq_tally,
        "wb_color_matrix_and_look_audit": wb_color_look,
        "proxy_clipname_and_sidecar_audit": proxy_clipname_sidecar,
        "assignable_zoom_ciz_and_fn_audit": assignable_zoom_ciz_fn,
        "falsecolor_lpcm_tc_ub_audit": falsecolor_lpcm_tc_ub,
        "playback_shotmark_and_ae_audit": playback_shotmark_ae,
        "metadata_gyro_catalyst_and_anamorphic_audit": gyroflow_anamorphic_ibis,
        "interval_cache_and_ftp_audit": interval_cache_ftp,
        "lut3d_cube_tetrahedral_and_sdi_hdmi_audit": lut3d_sdi_hdmi,
        "c2pa_lens_shading_and_mc_fleet_audit": c2pa_shading_mc,
        "hdr_hlg_bt2100_and_display_assist_audit": hdr_hlg_assist,
        "hdmi_raw_prores_breathing_and_mishoe_clock_audit": proresraw_breathing_mishoe,
        "usb_uvc_uac_srt_and_crsdk_ptp_audit": uvc_srt_crsdk,
        "mxf_mp4_essence_ptpv2_and_tally_umd_audit": mxf_mp4_tally,
        "vp_ledwall_ecs_freed_and_artnet_audit": vp_ledwall_freed,
        "xavc_hevc_intra_aces_idt_and_fz100_audit": xavc_hevc_aces_fz100,
        "realhw_cp_rtos_and_backup_bin_audit": realhw_cp_backup,
        "realhw_mpr_dmm_rec_pipeline_bridge_audit": realhw_mpr_dmm_bridge,
        "realhw_lens_ibis_audio_hdmi_peripheral_bridge_audit": realhw_peripheral_bridge,
        "realhw_physical_controls_tally_fan_and_power_audit": realhw_controls_fan_power,
        "realhw_wifi_bt_usb_uvc_network_bridge_audit": realhw_network_usb_bridge,
        "realhw_imx510_cmos_dualbase_iso_lut_color_pipeline_audit": realhw_imx510_color,
        "realhw_cfexpress_sdxc_exfat_rsv_ufu_coexistence_audit": realhw_cfexpress_sdxc_ufu,
        "realhw_cxd90057_cxd90058_sabin_codec_audit": realhw_cxd90057_cxd90058_sabin,
        "realhw_c2pa_cert_vmcbncm1_tc_gyro_meta_audit": realhw_c2pa_tc_gyro,
        "realhw_wbi2_hibdrv_hibernation_isolation_audit": realhw_wbi2_hibdrv,
        "realhw_hdmi_braw_wpa3_702_delta_audit": realhw_hdmi_braw_wpa3_702_delta,
        "realhw_emount_info3d_breathing_02cf0232_audit": realhw_emount_info3d_breathing_02cf0232,
        "realhw_fx3_vs_fx3a_and_xlrh1_mishoe_audit": realhw_fx3_vs_fx3a_and_xlrh1_mishoe,
        "realhw_nouvc_dcc1_pd_lut_path_cineei_audit": realhw_nouvc_dcc1_lut_cineei,
        "realhw_fan_pwm_shutter_angle_and_lut_601_702_split_audit": realhw_fan_pwm_shutter_lut_split,
        "realhw_big6_noend_camset_slot1_and_vmcbncm1_audit": realhw_big6_noend_camset_vmcbncm1,
        "realhw_desqueeze_165x_focusmap_simult_and_shocklesswb_audit": realhw_desqueeze_focusmap_shocklesswb,
        "realhw_hdmi_log1080_proxy_vault_and_focusmag_brightmon_audit": realhw_hdmi_log1080_proxy_focusmag_brightmon,
        "realhw_filesettings_shotmark_tcregen_and_reclamp_audit": realhw_filesettings_shotmark_tcregen_reclamp,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python3 -m fx3_firmware_lab",
        description="Clean-room Sony FX3/FX6 UFU container, HAITA/BK4 feature, .uxc/LDEC/CJK font, IMX510/XAVC codec, .cube 3D LUT / RTMD, WBI2/hibdrv/ELF64 ABI, global.xdb/128-page menu, 4-ch audio/TC/HDMI-SDI, E-Mount PZ/PDAF/Breathing/IBIS, Shutter Angle/ECS/S&Q/Tally/Curtain, WB/Base Look/Paint Matrix/Calibration, Dual-Slot Proxy/CamID-Reel/NonRealTimeMeta XML, Assignable/CIZ/Touch-AF/Big6+Fn, False Color/EL-Zone S-Log3/LPCM DSP/SMPTE UB, Playback/Thumbnail/ShotMark EssenceMark XML/Push Auto Iris AE Shift, Gyroflow/Catalyst RTMD/Anamorphic 5-Axis IBIS/IMX510 Rolling-Shutter, Interval Rec/Picture Cache DDR/Wired USB-LAN FTP P12, User 3D LUT Tetrahedral/AVI InfoFrame/HDMI->12G-SDI REC-Trigger, C2PA 2.1/cnflasha Key-Vault/E-Mount Shading-CA-Distortion/Monitor & Control Wired PTP-IP Fleet, ITU-R BT.2100 ARIB STD-B67 HLG/Gamma Display Assist/CTA-861.3 HDR InfoFrame 0x87, HDMI RAW 16->12 Log ProRes RAW/BRAW/Focus Breathing FOV Guard/MI-Shoe 48kHz PLL Drift/OB-Clamp, USB-C UVC 1.5/UAC 2.0/Wired P12-Safe SRT-RTMPS/CRSDK PTP Flash-Opcode Firewall, XAVC MXF OP1a vs MP4 ISO-BMFF Essence/UMID/RDD-18 + PTPv2 + TSL UMD v5.0 Tally, Virtual Production LED-Volume Brompton/Megapixel ECS Solver + Wired FreeD D1 LiveLink + P12-Safe Art-Net 4 / sACN Shutter-Sync, BIONZ XR XAVC HS/XAVC S-I + ACES 1.3/2.0 S-Log3/S-Gamut3.Cine IDT + NP-FZ100 InfoLITHIUM C-Pin, Real-Hardware U2 cpapp-b.bin CP RTOS / Route-1 vs Route-2 + U3 Backup.bin 819->840 / 0xfa0080, Phase 140 Real-Hardware libMpr / osal_uipc / DMM MAIN Card-Recording & Parameter-Binding ABI Bridge, Phase 146 Real-Hardware Stage-B Peripheral Bridge, Phase 149 Real-Hardware ILME-FX3 Controls/Keymap, Cooling Fan PWM/Thermal Override, 3x Tally LEDs & NP-FZ100/USB-PD Power Bridge, Phase 152 Real-Hardware Wi-Fi 802.11ac, BLE Creators' App vs FX6 M&C, USB Type-C MSC 054C:0DA1/MTP/UVC & Wired USB-LAN Gigabit FTP Bridge, Phase 156 Real-Hardware IMX510 CMOS Sensor Cal, Dual-Base ISO 800/12800 HCG/LCG & S-Log3/.cube MLUT Color Pipeline, Phase 159 Real-Hardware Dual-Slot CFexpress Type A / SDXC UHS-II Media Bridge, .RSV Clip Salvage & Official Sony BODYDATA.DAT (\\\\x89UFU) Coexistence Guard, Phase 164 Real-Hardware CXD90057 (Mira) + CXD90058 (Cetus) Dual-BIONZ-XR Inter-Chip IPC, sabin 32-bit SA-DSP Microcode & XAVC-I / HEVC Hardware Codec Boundary, Phase 169 Real-Hardware p12:/cert/RQ_LIC.DAT C2PA Lock, VMC-BNCM1 EXT-LK SMPTE-12M TC & NonRealTimeMeta.xml IMX510 Gyro/Lens Provenance, Phase 174 Real-Hardware p5:/wbi (WBI2 / hibdrv.ko) Hibernation Snapshot Isolation, Zero-Write Lock & Stock/Stage-B Cold-Boot Determinism, Phase 179 Real-Hardware FX3 Ver. 7.02 vs FX6 Ver. 6.01 Generation-Delta Bridge, Phase 183 Real-Hardware MIRA_CETUS2 E-Mount info7/info8/info3D Serial Handshake, Sony Lens ID Filter ((lens_id >> 14) == 3), 0x02cf0232 Focus Breathing, p18:/lens/LENSFILE.BIN & Monitor & Control 2.1.0+ Focus Map, Phase 189 Real-Hardware ILME-FX3 (7.02) vs ILME-FX3A (2.02) LCD/NFC/IR Branch Divergence & XLR-H1 MI-Shoe 48kHz/24bit 4ch Audio Bridge, Phase 192 (40th Milestone Auditor, 40/40) Real-Hardware ILME-FX3 (Ver. 7.02) No-UVC USB Gadget, USB-PD (NP-FZ100) vs DC-C1 (>=65W/5A), Dual-Media .cube User LUT Path-Asymmetry & Cine EI (800/12800), Phase 197 (41st Auditor, 41/41) Real-Hardware ILME-FX3 (Ver. 7.02) 4-Mode Fan PWM, Independent Shutter Mode (Speed vs Angle 5.6..64F/360) & Ver. 6.01 vs Ver. 7.00/7.02 p2:/setting User LUT Binary Slot Split, Phase 203 (42nd Auditor, 42/42) Real-Hardware ILME-FX3 (Ver. 7.02) BIG6 [Home (Lower Left)] Zero e-ND Actuator Boundary, Slot-1 CAMSET Dual-Media Path Split & VMC-BNCM1 Body-Only TC IN / HDMI TC OUT, Phase 205 (43rd Auditor, 43/43) Real-Hardware ILME-FX3 (Ver. 7.02) [De-Squeeze Display] (1.6x=1.65x & 4 Hard Locks / HDMI RAW Bypass), External M&C Focus Map (>=150fps Cutoff) & [Simult. + Auto Switch] / [Shockless WB], Phase 211 (44th Auditor, 44/44) Real-Hardware ILME-FX3 (Ver. 7.02) HDMI Log 1080p vs Off(HDMI Only) 4K, Proxy Coupled Vault & FocusMag/BrightMon, and Phase 218 (45th Milestone Auditor, 45/45) Real-Hardware ILME-FX3 (Ver. 7.02) File Settings 37-Char/SDHC Lock + Shot Mark1/2, TC Regenerate Slot-1 & EXT-LK Release, and REC Lamp Coupled Rear+Top Tally auditor.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_all = sub.add_parser("audit-all", help="Run all 45 firmware lab auditors and emit JSON")
    p_all.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode without local donors")
    p_all.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    sub.add_parser("audit-ufu", help="Run keyless UFU/FDAT/UDTRFIRM & SDM2 structural audit")

    p_haita = sub.add_parser("audit-haita", help="Run FX3 ALCIN_UUD vs FX6 HAITA/BK4 differential audit")
    p_haita.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")

    p_uxc = sub.add_parser("audit-uxc", help="Run hardware-free .uxc / CPU LDEC asset audit")
    p_uxc.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")

    p_ml = sub.add_parser(
        "audit-multilang",
        help="Run 62-pack .uxc multi-language, CJK/JP/EN font cmap, and CPU sprite sweep audit",
    )
    p_ml.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")

    p_sc = sub.add_parser(
        "audit-sensor-codec",
        help="Run Phase 31 IMX510 sensor, Dual Base ISO, HDMI RAW, XAVC encoder, and slot/video boundary audit",
    )
    p_sc.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")

    p_lr = sub.add_parser(
        "audit-lut-rtmd",
        help="Run Phase 37 .cube (17^3/33^3) LUT sanitizer/P1+P11 packer and Sony RTMD (0xE304 IMX510 IBIS) audit",
    )
    p_lr.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")

    p_we = sub.add_parser(
        "audit-wbi-elf",
        help="Run Phase 43 WBI2 hibernation snapshot, hibdrv mismatch guard, and pure-Python ELF64 .dynsym/DT_NEEDED ABI diff",
    )
    p_we.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")

    p_xm = sub.add_parser(
        "audit-xdb-menu",
        help="Run Phase 46 global.xdb UX database & 128-page FX6-on-FX3 multilingual menu / hardware predicate audit",
    )
    p_xm.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")

    p_at = sub.add_parser(
        "audit-audio-tc-hdmi",
        help="Run Phase 51 4-ch 24-bit 48kHz XLR-H1 audio, SMPTE 12M TC (VMC-BNCM1 EXT-LK & HDMI TC), and 12G-SDI->HDMI Type-A 16-bit RAW matrix audit",
    )
    p_at.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")

    p_em = sub.add_parser(
        "audit-emount-af",
        help="Run Phase 55 E-Mount Power Zoom (PZ), 627-pt Fast Hybrid PDAF, Focus Breathing (UDAM/RTMD), and 5-axis IBIS/OSS matrix audit",
    )
    p_em.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")

    p_st = sub.add_parser(
        "audit-shutter-tally",
        help="Run Phase 60 Shutter Angle (5.6..360 deg), ECS, S&Q (1..240fps), Tally LEDs, and FX3 Mechanical Shutter Curtain Protection audit",
    )
    p_st.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")

    p_wb = sub.add_parser(
        "audit-wb-color-look",
        help="Run Phase 65 White Balance (Shockless WB/ATW/WHT BAL soft-map), Base Look, Paint 3x3 Color Matrix, and cnflasha Calibration audit",
    )
    p_wb.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_wb.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_pc = sub.add_parser(
        "audit-proxy-clipname",
        help="Run Phase 70 Dual-Slot Proxy (XAVC HS/S), CamID/Reel# Clip Naming, and NonRealTimeMeta.xml Sidecar audit",
    )
    p_pc.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_pc.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_media = sub.add_parser("audit-recording-media", help="Decode a local video and compare its container and Sony XML dimensions")
    p_media.add_argument("media", type=Path, help="Path to a local video file or elementary stream")
    p_media.add_argument("--sidecar", type=Path, help="Sony XML path (defaults to adjacent <clip stem>M01.XML)")
    p_media.add_argument("--role", choices=("unknown", "main", "monitor", "proxy"), default="unknown",
                         help="Source role established by the caller")
    p_media.add_argument("--stream", type=int, help="ffprobe stream index, required for multiple video streams")
    p_media.add_argument("--input-scope", choices=("file", "prefix"), default="file",
                         help="Identify when the bytes supplied are only a prefix of the source file")
    p_media_scan = p_media.add_mutually_exclusive_group()
    p_media_scan.add_argument("--full-scan", action="store_true", help="Decode the selected video stream through EOF")
    p_media_scan.add_argument("--sample-packets", type=int, default=64,
                              help="Number of packets to sample from the start (default: 64)")
    p_media.add_argument("--timeout", type=float, default=180, help="Seconds per ffprobe invocation (default: 180)")

    p_ac = sub.add_parser(
        "audit-assignable-ciz",
        help="Run Phase 75 Assignable Buttons (FX6 1..11 -> FX3), T/W 8-Step & Clear Image Zoom (CIZ), Touch AF + Anamorphic Desqueeze, and Big6/Fn Volatile BK4 Shadow audit",
    )
    p_ac.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_ac.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_fc = sub.add_parser(
        "audit-falsecolor-lpcm-ub",
        help="Run Phase 80 False Color / EL-Zone S-Log3 Exposure Mapping, 4-Ch 24-bit 48kHz LPCM Headroom & Limiter DSP, and SMPTE 12M User-Bits + TC Direction audit",
    )
    p_fc.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_fc.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_psa = sub.add_parser(
        "audit-playback-shotmark-ae",
        help="Run Phase 85 Playback/Thumbnail Presenter + p1 Media Firewall, ShotMark1/2 EssenceMark XML, and Push Auto Iris / AE Shift + P4 Auto-ND Redirect audit",
    )
    p_psa.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_psa.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_ga = sub.add_parser(
        "audit-gyroflow-anamorphic",
        help="Run Phase 89 Gyroflow/Catalyst Sony RTMD 2000Hz IMU, Anamorphic 5-Axis IBIS Asymmetric Gain, IMX510 Rolling-Shutter Readout, and Stock-CP IMU Calibration Immutability audit",
    )
    p_ga.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_ga.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_icf = sub.add_parser(
        "audit-interval-cache-ftp",
        help="Run Phase 93 Interval Recording Electronic-Shutter Wear Firewall, FX6 Picture Cache DDR Ring-Buffer, Wired USB-LAN FTP/FTPS P12 RF-Off, and NonRealTimeMeta XML audit",
    )
    p_icf.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_icf.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_lut3d = sub.add_parser(
        "audit-lut3d-sdi-hdmi",
        help="Run Phase 98 User 3D LUT (.cube 17^3/33^3/65^3) Domain/NaN Sanitizer & Tetrahedral vs Trilinear CXD90058 Quantization, S-Log3 HDMI AVI InfoFrame Guard, and HDMI->12G-SDI REC-Trigger Parity audit",
    )
    p_lut3d.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_lut3d.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_c2pa = sub.add_parser(
        "audit-c2pa-shading-mc",
        help="Run Phase 105 C2PA 2.1 / cnflasha Key-Vault Firewall, E-Mount Lens Shading/CA/Distortion + Unchipped Identity Fail-Safe, Monitor & Control Wired PTP-IP 4-Cam Fleet (P12), and Factory Shading/Defect-Pixel Preservation audit",
    )
    p_c2pa.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_c2pa.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_hlg = sub.add_parser(
        "audit-hdr-hlg-assist",
        help="Run Phase 111 ITU-R BT.2100 / ARIB STD-B67 HLG (HLG1/2/3 & BT.2020 vs BT.709), Gamma Display Assist EVF/LCD Isolation, CTA-861.3 HDMI HDR InfoFrame 0x87, and NonRealTimeMeta SMPTE UL Parity audit",
    )
    p_hlg.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_hlg.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_prbm = sub.add_parser(
        "audit-proresraw-breathing-mishoe",
        help="Run Phase 114 HDMI 16-bit Linear->12-bit Log RAW ProRes RAW/BRAW Handshake, Focus-Breathing Dynamic FOV Crop vs RAW/120p Guard, MI-Shoe 48kHz I2S PLL 6h Drift Firewall, and Factory OB-Clamp Preservation audit",
    )
    p_prbm.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_prbm.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_usc = sub.add_parser(
        "audit-uvc-srt-crsdk",
        help="Run Phase 118 USB-C UVC 1.5/UAC 2.0, Wired P12-Safe SRT/RTMPS, & CRSDK PTP/PTP-IP Property + Flash-Opcode Firewall audit",
    )
    p_usc.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_usc.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_mmt = sub.add_parser(
        "audit-mxf-mp4-tally",
        help="Run Phase 122 XAVC MXF OP1a vs MP4 ISO-BMFF Essence/UMID/RDD-18, SMPTE ST 2059-2 PTPv2 Phase Sync, & Wired P12-Safe TSL UMD v5.0 Tally audit",
    )
    p_mmt.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_mmt.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_vp = sub.add_parser(
        "audit-vp-ledwall-freed",
        help="Run Phase 128 VP LED-Volume Brompton/Megapixel ECS Solver, Wired FreeD D1 LiveLink, & P12-Safe Art-Net 4 / sACN Shutter-Sync audit",
    )
    p_vp.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_vp.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_xaf = sub.add_parser(
        "audit-xavc-aces-fz100",
        help="Run Phase 133 BIONZ XR XAVC HS/XAVC S-I/XAVC-I, ACES 1.3/2.0 S-Log3/S-Gamut3.Cine IDT, & NP-FZ100 InfoLITHIUM C-Pin auditor",
    )
    p_xaf.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_xaf.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rhcp = sub.add_parser(
        "audit-realhw-cp-backup",
        help="Run Phase 137 Real-Hardware Unknowns U2 (cpapp-b.bin CP RTOS & Route-1 vs Route-2) and U3 (Backup.bin 819->840 / 0x00fa0080 Bank 0/1 & calibration) auditor",
    )
    p_rhcp.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rhcp.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rhmp = sub.add_parser(
        "audit-realhw-mpr-dmm-bridge",
        help="Run Phase 140 Real-Hardware libMpr / osal_uipc / DMM MAIN Card-Recording & Parameter-Binding ABI Bridge auditor",
    )
    p_rhmp.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rhmp.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rhpb = sub.add_parser(
        "audit-realhw-peripheral-bridge",
        help="Run Phase 146 Real-Hardware Stage-B Peripheral Bridge (E-Mount Lens p18, 5-Axis IBIS vs Catalyst, MI-Shoe XLR-H1 4ch Audio, HDMI Type-A / Multi-USB TC-IN vs 12G-SDI / BNC) auditor",
    )
    p_rhpb.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rhpb.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rhcfp = sub.add_parser(
        "audit-realhw-controls-fan-power",
        help="Run Phase 149 Real-Hardware ILME-FX3 Physical Body Keymap, T/W Zoom Rocker, Cooling Fan PWM & Thermal Emergency Override, 3x Tally LEDs, and NP-FZ100 / USB-PD Power Telemetry auditor",
    )
    p_rhcfp.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rhcfp.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rhnub = sub.add_parser(
        "audit-realhw-network-usb-bridge",
        help="Run Phase 152 Real-Hardware Wi-Fi 802.11ac (p12/p13 RF NVS Lock), BLE Creators' App vs FX6 Non-Blocking Daemon Bridge, USB Type-C Multi-Role (MSC 054C:0DA1/MTP/UVC), and Wired USB-LAN Gigabit FTP / Monitor & Control auditor",
    )
    p_rhnub.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rhnub.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rhimx = sub.add_parser(
        "audit-realhw-imx510-color-pipeline",
        help="Run Phase 156 Real-Hardware IMX510 CMOS Sensor Cal (psd.bin/defdet.bin), Dual-Base ISO 800/12800 (LCG/HCG) Cine EI, and S-Log3 / .cube 3D MLUT Stage-B Color Pipeline auditor",
    )
    p_rhimx.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rhimx.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rhmedia = sub.add_parser(
        "audit-realhw-cfexpress-sdxc-ufu",
        help="Run Phase 159 Real-Hardware Dual-Slot CFexpress Type A / SDXC UHS-II Media Bridge, .RSV Clip Salvage & Official Sony BODYDATA.DAT (\\x89UFU) Coexistence Guard auditor",
    )
    p_rhmedia.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rhmedia.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rhsabin = sub.add_parser(
        "audit-realhw-cxd90057-cxd90058-sabin",
        help="Run Phase 164 Real-Hardware CXD90057 (Mira) + CXD90058 (Cetus) Dual-SoC IPC, sabin 32-bit SA-DSP Microcode & XAVC-I / HEVC Hardware Codec Boundary auditor",
    )
    p_rhsabin.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rhsabin.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rhc2pa = sub.add_parser(
        "audit-realhw-c2pa-tc-gyro-meta",
        help="Run Phase 169 Real-Hardware p12:/cert/RQ_LIC.DAT C2PA Authenticity License Lock, VMC-BNCM1 EXT-LK SMPTE-12M TC & /dev/rtc0 User-Bit Bridge, and NonRealTimeMeta.xml IMX510 Gyro/Lens Catalyst/Resolve Provenance auditor",
    )
    p_rhc2pa.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rhc2pa.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rhwbi = sub.add_parser(
        "audit-realhw-wbi2-hibdrv-isolation",
        help="Run Phase 174 Real-Hardware p5:/wbi (WBI2 / hibdrv.ko) Hibernation Snapshot Isolation, Zero-Write Lock & Stock/Stage-B Cold-Boot Determinism auditor",
    )
    p_rhwbi.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rhwbi.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rh702 = sub.add_parser(
        "audit-realhw-hdmi-braw-wpa3-702-delta",
        help="Run Phase 179 (37th Auditor) Real-Hardware FX3 Ver. 7.02 vs FX6 Ver. 6.01 Generation-Delta Bridge (Type-A HDMI BRAW vs Masked 12G-SDI, WPA2/WPA3-Only, 1.5x/1.6x Anamorphic De-Squeeze & Auto USB-LAN / Dual-Slot Telemetry) auditor",
    )
    p_rh702.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rh702.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rh183 = sub.add_parser(
        "audit-realhw-emount-info3d-breathing",
        help="Run Phase 183 (38th Auditor) Real-Hardware MIRA_CETUS2 E-Mount info7/info8/info3D Serial Handshake, Sony Lens ID Filter ((lens_id >> 14) == 3), 0x02cf0232 Focus Breathing, p18:/lens/LENSFILE.BIN & Monitor & Control 2.1.0+ Focus Map auditor",
    )
    p_rh183.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rh183.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rh189 = sub.add_parser(
        "audit-realhw-fx3a-and-xlrh1-mishoe",
        help="Run Phase 189 (39th Auditor) Real-Hardware ILME-FX3 (Ver. 7.02) vs ILME-FX3A (Ver. 2.02) LCD/NFC/IR Branch Divergence & XLR-H1 MI-Shoe 48kHz/24bit 4ch Audio Bridge auditor",
    )
    p_rh189.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rh189.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rh192 = sub.add_parser(
        "audit-realhw-nouvc-dcc1-lut-cineei",
        help="Run Phase 192 (40th Milestone Auditor, 40/40) Real-Hardware ILME-FX3 (Ver. 7.02) No-UVC USB Gadget, USB-PD (NP-FZ100) vs DC-C1 (>=65W/5A), Dual-Media .cube User LUT Path-Asymmetry & Cine EI (800/12800) auditor",
    )
    p_rh192.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rh192.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rh197 = sub.add_parser(
        "audit-realhw-fan-pwm-shutter-lut-split",
        help="Run Phase 197 (41st Auditor, 41/41) Real-Hardware ILME-FX3 (Ver. 7.02) 4-Mode Fan PWM (Auto/Minimum/Off in Rec/Always Off, Zero Auto1/Auto2), Independent Shutter Mode (Speed vs Angle 5.6..64F/360) & Ver. 6.01 vs Ver. 7.00/7.02 p2:/setting User LUT Binary Slot Split auditor",
    )
    p_rh197.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rh197.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rh203 = sub.add_parser(
        "audit-realhw-big6-noend-camset-vmcbncm1",
        help="Run Phase 203 (42nd Auditor, 42/42) Real-Hardware ILME-FX3 (Ver. 7.02) BIG6 [Home (Lower Left)] Zero e-ND Actuator Boundary, Slot-1 CAMSET Dual-Media Path Split & VMC-BNCM1 Body-Only TC IN / HDMI TC OUT auditor",
    )
    p_rh203.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rh203.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rh205 = sub.add_parser(
        "audit-realhw-desqueeze-focusmap-shocklesswb",
        help="Run Phase 205 (43rd Auditor, 43/43) Real-Hardware ILME-FX3 (Ver. 7.02) [De-Squeeze Display] (1.6x=1.65x & 4 Hard Locks / HDMI RAW Bypass), External M&C Focus Map (>=150fps Cutoff) & [Simult. + Auto Switch] / [Shockless WB] auditor",
    )
    p_rh205.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rh205.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rh211 = sub.add_parser(
        "audit-realhw-hdmi-log1080-proxy-focusmag-brightmon",
        help="Run Phase 211 (44th Auditor, 44/44) Real-Hardware ILME-FX3 (Ver. 7.02) HDMI Log 1080p vs Off(HDMI Only) 4K 10-bit, Px Proxy Coupled Vault & Focus Magnifier / Bright Monitoring auditor",
    )
    p_rh211.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rh211.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    p_rh218 = sub.add_parser(
        "audit-realhw-filesettings-shotmark-tcregen-reclamp",
        help="Run Phase 218 (45th Milestone Auditor, 45/45) Real-Hardware ILME-FX3 (Ver. 7.02) File Settings 37-Char/SDHC Lock + Shot Mark1/2, TC Regenerate Slot-1 & EXT-LK Release, and REC Lamp Coupled Rear+Top Tally auditor",
    )
    p_rh218.add_argument("--clean-room", action="store_true", help="Force synthetic clean-room mode")
    p_rh218.add_argument("--json", action="store_true", help="Emit deterministic JSON (default behavior)")

    args = parser.parse_args(argv)

    if args.command == "audit-recording-media":
        if not math.isfinite(args.timeout) or args.timeout <= 0:
            p_media.error("--timeout must be a positive finite number")
        if args.sample_packets <= 0:
            p_media.error("--sample-packets must be positive")
        try:
            payload = audit_recording_media(
                args.media, sidecar=args.sidecar, role=args.role, stream_index=args.stream,
                full_scan=args.full_scan, sample_packets=args.sample_packets,
                input_scope=args.input_scope, timeout=args.timeout,
            )
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            p_media.exit(1, f"audit-recording-media: {exc}\n")
        sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
        return int(payload["video_stream"]["decode"]["error"] is not None)

    if args.command == "audit-all":
        payload = run_audit_all(clean_room=bool(args.clean_room))
    elif args.command == "audit-ufu":
        payload = audit_ufu_suite()
    elif args.command == "audit-haita":
        payload = haita_report_to_dict(analyze_haita_and_bk4_features(clean_room=bool(args.clean_room)))
    elif args.command == "audit-uxc":
        payload = uxc_report_to_dict(inspect_uxc_and_ldec(clean_room=bool(args.clean_room)))
    elif args.command == "audit-multilang":
        payload = multilang_report_to_dict(verify_multilang_and_fonts(clean_room=bool(args.clean_room)))
    elif args.command == "audit-sensor-codec":
        payload = sensor_codec_report_to_dict(
            analyze_sensor_and_codec_compatibility(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-lut-rtmd":
        payload = cube_lut_and_rtmd_report_to_dict(
            analyze_cube_lut_and_rtmd(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-wbi-elf":
        payload = wbi_hibdrv_and_elf_abi_report_to_dict(
            analyze_wbi_hibdrv_and_elf_abi(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-xdb-menu":
        payload = global_xdb_and_menu_tree_report_to_dict(
            analyze_global_xdb_and_menu_tree(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-audio-tc-hdmi":
        payload = audio_tc_hdmi_sdi_routing_report_to_dict(
            analyze_audio_tc_hdmi_sdi_routing(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-emount-af":
        payload = emount_af_breathing_and_ibis_report_to_dict(
            analyze_emount_af_breathing_and_ibis(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-shutter-tally":
        payload = shutter_ecs_sq_and_tally_report_to_dict(
            analyze_shutter_ecs_sq_and_tally(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-wb-color-look":
        payload = wb_color_matrix_and_look_report_to_dict(
            analyze_wb_color_matrix_and_look(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-proxy-clipname":
        payload = proxy_clipname_and_sidecar_report_to_dict(
            analyze_proxy_clipname_and_sidecar(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-assignable-ciz":
        payload = assignable_zoom_ciz_and_fn_report_to_dict(
            analyze_assignable_zoom_ciz_and_fn(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-falsecolor-lpcm-ub":
        payload = falsecolor_lpcm_tc_ub_report_to_dict(
            analyze_falsecolor_lpcm_tc_ub(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-playback-shotmark-ae":
        payload = playback_shotmark_and_ae_report_to_dict(
            analyze_playback_shotmark_and_ae(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-gyroflow-anamorphic":
        payload = metadata_gyro_catalyst_and_anamorphic_report_to_dict(
            analyze_metadata_gyro_catalyst_and_anamorphic(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-interval-cache-ftp":
        payload = interval_cache_and_ftp_report_to_dict(
            analyze_interval_cache_and_ftp(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-lut3d-sdi-hdmi":
        payload = lut3d_cube_tetrahedral_and_sdi_hdmi_report_to_dict(
            analyze_lut3d_cube_tetrahedral_and_sdi_hdmi(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-c2pa-shading-mc":
        payload = c2pa_lens_shading_and_mc_fleet_report_to_dict(
            analyze_c2pa_lens_shading_and_mc_fleet(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-hdr-hlg-assist":
        payload = hdr_hlg_bt2100_and_display_assist_report_to_dict(
            analyze_hdr_hlg_bt2100_and_display_assist(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-proresraw-breathing-mishoe":
        payload = hdmi_raw_prores_breathing_and_mishoe_clock_report_to_dict(
            analyze_hdmi_raw_prores_breathing_and_mishoe_clock(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-uvc-srt-crsdk":
        payload = usb_uvc_uac_srt_and_crsdk_ptp_report_to_dict(
            analyze_usb_uvc_uac_srt_and_crsdk_ptp(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-mxf-mp4-tally":
        payload = mxf_mp4_essence_ptpv2_and_tally_umd_report_to_dict(
            analyze_mxf_mp4_essence_ptpv2_and_tally_umd(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-vp-ledwall-freed":
        payload = vp_ledwall_ecs_freed_and_artnet_report_to_dict(
            analyze_vp_ledwall_ecs_freed_and_artnet(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-xavc-aces-fz100":
        payload = xavc_hevc_intra_aces_idt_and_fz100_report_to_dict(
            analyze_xavc_hevc_intra_aces_idt_and_fz100(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-realhw-cp-backup":
        payload = realhw_cp_rtos_and_backup_bin_report_to_dict(
            analyze_realhw_cp_rtos_and_backup_bin(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-realhw-mpr-dmm-bridge":
        payload = realhw_mpr_dmm_rec_pipeline_bridge_report_to_dict(
            analyze_realhw_mpr_dmm_rec_pipeline_bridge(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-realhw-peripheral-bridge":
        payload = realhw_lens_ibis_audio_hdmi_peripheral_bridge_report_to_dict(
            analyze_realhw_lens_ibis_audio_hdmi_peripheral_bridge(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-realhw-controls-fan-power":
        payload = realhw_physical_controls_tally_fan_and_power_report_to_dict(
            analyze_realhw_physical_controls_tally_fan_and_power(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-realhw-network-usb-bridge":
        payload = realhw_wifi_bt_usb_uvc_network_bridge_report_to_dict(
            analyze_realhw_wifi_bt_usb_uvc_network_bridge(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-realhw-imx510-color-pipeline":
        payload = realhw_imx510_cmos_dualbase_iso_lut_color_pipeline_report_to_dict(
            analyze_realhw_imx510_cmos_dualbase_iso_lut_color_pipeline(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-realhw-cfexpress-sdxc-ufu":
        payload = realhw_cfexpress_sdxc_exfat_rsv_and_ufu_coexistence_report_to_dict(
            analyze_realhw_cfexpress_sdxc_exfat_rsv_and_ufu_coexistence(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-realhw-cxd90057-cxd90058-sabin":
        payload = realhw_cxd90057_cxd90058_sabin_codec_report_to_dict(
            analyze_realhw_cxd90057_cxd90058_sabin_codec(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-realhw-c2pa-tc-gyro-meta":
        payload = realhw_c2pa_cert_vmcbncm1_tc_and_gyro_meta_report_to_dict(
            analyze_realhw_c2pa_cert_vmcbncm1_tc_and_gyro_meta(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-realhw-wbi2-hibdrv-isolation":
        payload = realhw_wbi2_hibdrv_hibernation_isolation_report_to_dict(
            analyze_realhw_wbi2_hibdrv_hibernation_isolation(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-realhw-hdmi-braw-wpa3-702-delta":
        payload = realhw_hdmi_braw_wpa3_702_delta_report_to_dict(
            analyze_realhw_hdmi_braw_wpa3_702_delta(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-realhw-emount-info3d-breathing":
        payload = realhw_emount_info3d_breathing_02cf0232_report_to_dict(
            analyze_realhw_emount_info3d_breathing_02cf0232(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-realhw-fx3a-and-xlrh1-mishoe":
        payload = realhw_fx3_vs_fx3a_and_xlrh1_mishoe_report_to_dict(
            analyze_realhw_fx3_vs_fx3a_and_xlrh1_mishoe(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-realhw-nouvc-dcc1-lut-cineei":
        payload = realhw_nouvc_dcc1_pd_lut_path_cineei_report_to_dict(
            analyze_realhw_nouvc_dcc1_pd_lut_path_cineei(clean_room=bool(args.clean_room))
        )
    elif args.command == "audit-realhw-fan-pwm-shutter-lut-split":
        payload = realhw_fan_pwm_shutter_angle_and_lut_601_702_split_report_to_dict(
            analyze_realhw_fan_pwm_shutter_angle_and_lut_601_702_split(
                clean_room=bool(args.clean_room)
            )
        )
    elif args.command == "audit-realhw-big6-noend-camset-vmcbncm1":
        payload = realhw_big6_noend_camset_slot1_and_vmcbncm1_report_to_dict(
            analyze_realhw_big6_noend_camset_slot1_and_vmcbncm1(
                clean_room=bool(args.clean_room)
            )
        )
    elif args.command == "audit-realhw-desqueeze-focusmap-shocklesswb":
        payload = realhw_desqueeze_165x_focusmap_simult_and_shocklesswb_report_to_dict(
            analyze_realhw_desqueeze_165x_focusmap_simult_and_shocklesswb(
                clean_room=bool(args.clean_room)
            )
        )
    elif args.command == "audit-realhw-hdmi-log1080-proxy-focusmag-brightmon":
        payload = realhw_hdmi_log1080_proxy_vault_and_focusmag_brightmon_report_to_dict(
            analyze_realhw_hdmi_log1080_proxy_vault_and_focusmag_brightmon(
                clean_room=bool(args.clean_room)
            )
        )
    elif args.command == "audit-realhw-filesettings-shotmark-tcregen-reclamp":
        payload = realhw_filesettings_shotmark_tcregen_and_reclamp_report_to_dict(
            analyze_realhw_filesettings_shotmark_tcregen_and_reclamp(
                clean_room=bool(args.clean_room)
            )
        )
    else:
        parser.error(f"Unknown command: {args.command}")
        return 2

    sys.stdout.write(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    return 0 if payload.get("all_checks_passed", False) else 1


if __name__ == "__main__":
    raise SystemExit(main())
