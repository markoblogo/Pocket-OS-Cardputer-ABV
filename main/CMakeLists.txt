idf_component_register(
    SRCS
        "main.cpp"
        "speech/synth.cpp"
        "narration.cpp"
        "video_player.cpp"
        "gallery.cpp"
        "emulator_media.cpp"
        "games_app.cpp"
        "games_core.cpp"
        "plaud_app.cpp"
        "plaud_session.cpp"
        "gnss_service.cpp"
        "journey_service.cpp"
        "persistence.cpp"
        "note_store.cpp"
        "reader_state.cpp"
        "transfer_security.cpp"
        "lib/adafruit_tca8418/Adafruit_TCA8418.cpp"
    INCLUDE_DIRS
        "."
        "assets"
        "lib/adafruit_tca8418"
    REQUIRES
        mbedtls
        M5Unified
        minimp3
        esp_driver_spi
        esp_driver_uart
        esp_app_format
        esp_driver_gpio
        esp_event
        esp_http_server
        esp_https_server
        app_update
        esp_http_client
        esp_netif
        esp_wifi
        fatfs
        nvs_flash
        sdmmc
        spiffs
)
if(POCKET_EMULATOR_MEDIA)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE POCKET_EMULATOR_MEDIA=1)
endif()
if(POCKET_USTM)
    target_sources(${COMPONENT_LIB} PRIVATE
        ustm/pocket_ai.cpp ustm/vendor/calcseek_engine.c ustm/vendor/calcseek_weights.c)
    target_compile_definitions(${COMPONENT_LIB} PRIVATE POCKET_USTM=1)
endif()
if(POCKET_WIRELESS)
    if(NOT CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE OR NOT CONFIG_ESP_HTTPS_SERVER_ENABLE OR NOT CONFIG_PARTITION_TABLE_CUSTOM_FILENAME STREQUAL "partitions_ota.csv")
        message(FATAL_ERROR "Use the OTA profile with rollback and HTTPS")
    endif()
    target_compile_definitions(${COMPONENT_LIB} PRIVATE POCKET_WIRELESS=1)
    target_sources(${COMPONENT_LIB} PRIVATE wireless.cpp home_setup.cpp home_pair.cpp)
endif()

# Keep the launcher and integrated applications within the OTA slot.
set_source_files_properties(main.cpp PROPERTIES COMPILE_OPTIONS "-Os")
