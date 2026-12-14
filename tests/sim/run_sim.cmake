# Feed a command script to the simulator and check the expected messages.
# Variables: SIM (executable), SCRIPT (input file), EXPECT (strings separated by '|').
execute_process(COMMAND "${SIM}" INPUT_FILE "${SCRIPT}"
                OUTPUT_VARIABLE out RESULT_VARIABLE rc TIMEOUT 60)
message("${out}")
if(NOT rc EQUAL 0)
    message(FATAL_ERROR "simulator exit code: ${rc}")
endif()
string(REPLACE "|" ";" expected "${EXPECT}")
foreach(text ${expected})
    string(FIND "${out}" "${text}" at)
    if(at EQUAL -1)
        message(FATAL_ERROR "missing in output: ${text}")
    endif()
endforeach()
