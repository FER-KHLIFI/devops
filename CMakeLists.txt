cmake_minimum_required(VERSION 3.16)
project(AccessNode VERSION 0.5.0 LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
add_library(accessnode_core src/access_node.cpp src/access_controller.cpp src/event_json.cpp)
target_include_directories(accessnode_core PUBLIC include)
add_executable(accessnode src/main.cpp)
target_link_libraries(accessnode PRIVATE accessnode_core)

option(ACCESSNODE_COVERAGE "Enable gcov coverage flags" OFF)
if(ACCESSNODE_COVERAGE)
    foreach(tgt accessnode_core accessnode)
        target_compile_options(${tgt} PRIVATE --coverage -O0 -g)
        target_link_options(${tgt} PRIVATE --coverage)
    endforeach()
endif()

option(ACCESSNODE_WITH_MQTT "Enable MQTT publishing with libmosquitto" OFF)
if(ACCESSNODE_WITH_MQTT)
    find_path(MOSQUITTO_INCLUDE_DIR mosquitto.h REQUIRED)
    find_library(MOSQUITTO_LIBRARY mosquitto REQUIRED)
    target_sources(accessnode PRIVATE src/mqtt_publisher.cpp)
    target_include_directories(accessnode PRIVATE ${MOSQUITTO_INCLUDE_DIR})
    target_link_libraries(accessnode PRIVATE ${MOSQUITTO_LIBRARY})
    target_compile_definitions(accessnode PRIVATE ACCESSNODE_WITH_MQTT)
endif()
add_executable(accessnode_tests tests/test_access_node.cpp)
target_link_libraries(accessnode_tests PRIVATE accessnode_core)
if(ACCESSNODE_COVERAGE)
    target_compile_options(accessnode_tests PRIVATE --coverage -O0 -g)
    target_link_options(accessnode_tests PRIVATE --coverage)
endif()
enable_testing()
# One CTest entry per test case -> one <testcase> per case in the JUnit report.
# Names start with the test id (UN-xx) used in the traceability matrix.
set(ACCESSNODE_TEST_CASES
    UN-01_badge_actif_accorde
    UN-02_badge_inconnu_refuse
    UN-03_badge_revoque_refuse
    UN-04_badge_invalide_refuse
    UN-05_deverrouillage_3s_limites
    UN-06_anti_rebond_1s
    UN-07_alarme_porte_10s_limites
    UN-08_reseau_indisponible_fail_secure
    UN-09_un_evenement_par_tentative
    UN-10_serialisation_json_v1
    UN-11_uuid_v4_et_horodatage_utc
    UN-12_echappement_json
    UN-13_controleur_hal_actionneurs
    UN-14_controleur_erreur_capteur_porte
    UN-15_scenario_historique_12_checks
    UN-16_performance_decision_p95
    UN-17_periode_lecture_porte_200ms)
foreach(tc ${ACCESSNODE_TEST_CASES})
    add_test(NAME ${tc} COMMAND accessnode_tests ${tc})
endforeach()

# Simulator (src/main.cpp and the MQTT publisher) driven by scripted input.
function(accessnode_sim_test name script port expect)
    add_test(NAME ${name} COMMAND ${CMAKE_COMMAND}
        -DSIM=$<TARGET_FILE:accessnode>
        -DSCRIPT=${CMAKE_SOURCE_DIR}/tests/sim/${script}
        "-DEXPECT=${expect}"
        -P ${CMAKE_SOURCE_DIR}/tests/sim/run_sim.cmake)
    set_tests_properties(${name} PROPERTIES ENVIRONMENT "ACCESSNODE_MQTT_PORT=${port}")
endfunction()
accessnode_sim_test(SIM-01_commandes_et_pannes commandes.txt 1
    "ACCESS_GRANTED|BADGE_REVOKED|BADGE_UNKNOWN|NETWORK_UNAVAILABLE|alert=ON|Unknown command|Unknown door value|Unknown network value|Time must be")
option(ACCESSNODE_BROKER_TESTS "Run the simulator test that needs a broker on 127.0.0.1:1883" OFF)
if(ACCESSNODE_WITH_MQTT)
    if(ACCESSNODE_BROKER_TESTS)
        accessnode_sim_test(SIM-02_publication_mqtt commandes.txt 1883
            "MQTT: connected|MQTT publish: sent|MQTT publish: skipped")
    endif()
    accessnode_sim_test(SIM-03_broker_injoignable commandes.txt 1
        "MQTT: not connected|MQTT publish: failed")
endif()
