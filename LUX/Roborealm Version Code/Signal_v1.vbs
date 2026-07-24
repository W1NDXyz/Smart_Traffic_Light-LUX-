' === RoboRealm VBScript to send color to Raspberry Pi ===
url = "http://192.168.0.20:5000/set"  ' <-- change this if your Pi IP is different

' Get object count from RoboRealm (from your Blob_Tracking or similar module)
count = GetVariable("BLOB_SIZE_COUNT")

' Prepare color JSON based on detection result
if count > 0 then
    data = "{""color"":""green""}"
else
    data = "{""color"":""red""}"
end if

' Create HTTP request object
Set objHTTP = CreateObject("MSXML2.XMLHTTP")

' Open POST request
objHTTP.open "POST", url, False
objHTTP.setRequestHeader "Content-Type", "application/json"

' Send JSON data to Pi
objHTTP.send data

' (Optional) You can check response if needed
response = objHTTP.responseText
SetVariable "HTTP_Response", response

