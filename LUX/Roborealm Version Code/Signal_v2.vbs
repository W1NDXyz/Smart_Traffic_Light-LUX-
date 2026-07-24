url = "http://192.168.0.20:5000/set"
count = GetVariable("BLOB_SIZE_COUNT")

if count > 0 then
    data = "{""color"":""green""}"
else
    data = "{""color"":""red""}"
end if

Set objHTTP = CreateObblobSizeCount = GetVariable("BLOB_SIZE_COUNT")
ject("MSXML2.XMLHTTP")
objHTTP.open "POST", url, False
objHTTP.setRequestHeader "Content-Type", "application/json"
objHTTP.send data

' Wait 1 second before next send
WScript.Sleep 1000
