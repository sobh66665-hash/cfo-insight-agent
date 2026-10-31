import re
def login(client, email, password):
    page=client.get("/login")
    match=re.search(r'name="csrf_token" value="([^"]+)"',page.text)
    assert match
    return client.post("/login",data={"email":email,"password":password,"csrf_token":match.group(1)},follow_redirects=False)
def test_office_cannot_open_another_offices_client(test_context):
    client,ids=test_context
    assert login(client,"a@example.test","correct-horse-battery").status_code==303
    assert client.get(f"/clients/{ids['client_a']}").status_code==200
    assert client.get(f"/clients/{ids['client_b']}").status_code==404
def test_client_list_only_contains_current_office_clients(test_context):
    client,ids=test_context
    assert login(client,"a@example.test","correct-horse-battery").status_code==303
    response=client.get("/clients")
    assert response.status_code==200 and "Client A" in response.text and "Client B" not in response.text
def test_private_pages_require_login(test_context):
    client,ids=test_context
    assert client.get("/clients",follow_redirects=False).status_code==401
    assert client.get(f"/clients/{ids['client_a']}",follow_redirects=False).status_code==401
def test_csv_upload_runs_server_side_validation_and_returns_internal_draft(test_context):
    client,ids=test_context
    assert login(client,"a@example.test","correct-horse-battery").status_code==303
    page=client.get(f"/clients/{ids['client_a']}/import")
    token=re.search(r'name="csrf_token" value="([^"]+)"',page.text).group(1)
    csv_data=b"date,revenue,cost,expenses,currency\n2026-01-01,1000,600,100,USD\n2026-02-01,1200,600,130,USD\n"
    response=client.post(f"/clients/{ids['client_a']}/import",data={"csrf_token":token,"date_column":"date","revenue_column":"revenue","cost_of_sales_column":"cost","operating_expenses_column":"expenses","currency_column":"currency"},files={"file":("synthetic.csv",csv_data,"text/csv")})
    assert response.status_code==200 and "مسودة داخلية للمراجعة" in response.text and "50.00" in response.text
def test_csv_upload_rejects_mismatched_client_currency(test_context):
    client,ids=test_context
    assert login(client,"a@example.test","correct-horse-battery").status_code==303
    page=client.get(f"/clients/{ids['client_a']}/import")
    token=re.search(r'name="csrf_token" value="([^"]+)"',page.text).group(1)
    csv_data=b"date,revenue,cost,currency\n2026-01-01,100,50,SAR\n"
    response=client.post(f"/clients/{ids['client_a']}/import",data={"csrf_token":token,"date_column":"date","revenue_column":"revenue","cost_of_sales_column":"cost","currency_column":"currency"},files={"file":("synthetic.csv",csv_data,"text/csv")})
    assert response.status_code==200 and "differs from the client currency" in response.text
