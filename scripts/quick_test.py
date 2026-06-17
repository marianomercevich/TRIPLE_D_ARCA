import httpx

r = httpx.get("http://127.0.0.1:3000/api/contribuyente/30645160394", timeout=60)
print("HTTP", r.status_code)
body = r.json()
print("cuit:", body["cuit"])
print("razon social:", body["data"]["persona"]["razonSocial"])
print("condicion_iva:", body["fiscal"]["condicion_iva"])
print("impuestos:", [i["descripcionImpuesto"] for i in body["fiscal"]["impuestos"]])
