# 13. Print whitelisted fields only

**The lesson:** When a response contains a credential, print only named safe fields, never "everything except the secret".

**Why:** Responses repeat secrets in places you did not expect: an error message, a free-text field, a nested object. Removing the one field you know about leaves the others, and the secret lands in the transcript.

**How to apply:** Write the secret straight to a file with tight permissions, then print a fixed list of fields you chose (an id, a status). For errors print only a name and a code. To find secrets in files, use a scanner that reports path and line, never the value.

**Example:** Do: `print(resp['inbox_id'], resp['status'])`. Don't: `del resp['api_key']; print(resp)`.
