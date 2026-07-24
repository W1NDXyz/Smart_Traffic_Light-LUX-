' === VBScript for RoboRealm ===
dim url, objCount, color, http

url = "http://192.168.0.20:5000/set"

' Get number of detected blobs
objCount = GetVariable("BLOB_SIZE_COUNT")

' Decide color
if objCount > 0 then
    color = "green"       ' Object detected ? Force green
else
    color = "release"     ' No object ? Return to normal cycle
end if

' Send the HTTP POST once per frame
Set http = CreateObject("MSXML2.XMLHTTP")
http.open "POST", url, False
http.setRequestHeader "Content-Type", "application/json"
http.send "{""color"":""" & color & """}"
Set http = Nothing

