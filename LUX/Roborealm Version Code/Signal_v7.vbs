' === VBScript for RoboRealm ===
dim lastState, currState
dim url, objCount, http

url = "http://192.168.0.20:5000/set"

' Get the object count from RoboRealm
objCount = GetVariable("BLOB_SIZE_COUNT")

' Determine current detection state
if objCount > 0 then
    currState = "green"
else
    currState = "none"
end if

' Only send request when the state changes
if currState <> lastState then
    Set http = CreateObject("MSXML2.XMLHTTP")
    http.open "POST", url, False
    http.setRequestHeader "Content-Type", "application/json"
    http.send "{""color"":""" & currState & """}"
    Set http = Nothing

    ' Update last state
    lastState = currState
end if
