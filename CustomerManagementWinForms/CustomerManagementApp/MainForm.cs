using MySqlConnector;
namespace CustomerManagementApp;

public sealed class MainForm : Form
{
    private readonly DataGridView customerGrid=Grid("gridCustomers");
    private readonly DataGridView transactionGrid=Grid("gridTransactions");
    private readonly TextBox name=new(){Name="txtCustomerName",Width=170};
    private readonly TextBox email=new(){Name="txtEmail",Width=180};
    private readonly TextBox phone=new(){Name="txtPhone",Width=130};
    private readonly TextBox search=new(){Name="txtSearchCustomer",Width=160};
    private readonly NumericUpDown customerId=new(){Name="numTransactionCustomerId",Minimum=1,Maximum=100000,Width=90};
    private readonly NumericUpDown amount=new(){Name="numAmount",Minimum=1,Maximum=1000000,DecimalPlaces=2,Value=100,Width=110};
    private readonly ComboBox type=new(){Name="cmbTransactionType",DropDownStyle=ComboBoxStyle.DropDownList,Width=120};
    private readonly Label status=new(){Name="lblStatus",AutoSize=true};

    public MainForm(string displayName)
    {
        Text=$"Customer Management System - {displayName}"; Name="MainForm";
        StartPosition=FormStartPosition.CenterScreen; Size=new Size(1050,680); MinimumSize=new Size(900,580);
        var tabs=new TabControl{Name="tabMain",Dock=DockStyle.Fill};
        var ct=new TabPage("Customers"){Name="tabCustomers"};
        var tt=new TabPage("Transactions"){Name="tabTransactions"};
        var cp=new Panel{Dock=DockStyle.Top,Height=125};
        Field(cp,"Name",name,12,8); Field(cp,"Email",email,245,8); Field(cp,"Phone",phone,490,8);
        cp.Controls.Add(Button("Add Customer","btnAddCustomer",12,65,AddCustomer));
        cp.Controls.Add(Button("Refresh","btnRefreshCustomers",145,65,()=>LoadCustomers()));
        Field(cp,"Search",search,300,65);
        cp.Controls.Add(Button("Search","btnSearchCustomer",500,65,()=>LoadCustomers(search.Text.Trim())));
        customerGrid.Dock=DockStyle.Fill; ct.Controls.Add(customerGrid); ct.Controls.Add(cp);

        var tp=new Panel{Dock=DockStyle.Top,Height=105};
        Field(tp,"Customer ID",customerId,12,8); Field(tp,"Type",type,205,8); Field(tp,"Amount",amount,400,8);
        type.Items.AddRange(new object[]{"Payment","Refund","Purchase"}); type.SelectedIndex=0;
        tp.Controls.Add(Button("Create Transaction","btnCreateTransaction",12,65,CreateTransaction));
        tp.Controls.Add(Button("Refresh","btnRefreshTransactions",180,65,LoadTransactions));
        transactionGrid.Dock=DockStyle.Fill; tt.Controls.Add(transactionGrid); tt.Controls.Add(tp);

        tabs.TabPages.AddRange(new[]{ct,tt}); Controls.Add(tabs);
        status.Dock=DockStyle.Bottom; status.Height=26; Controls.Add(status);
        Load+=(_,_)=>{LoadCustomers();LoadTransactions();};
    }

    private static DataGridView Grid(string n)=>new(){Name=n,AccessibleName=n,ReadOnly=true,
        AllowUserToAddRows=false,AllowUserToDeleteRows=false,AutoSizeColumnsMode=DataGridViewAutoSizeColumnsMode.Fill,
        SelectionMode=DataGridViewSelectionMode.FullRowSelect,MultiSelect=false,RowHeadersVisible=false};
    private static Button Button(string text,string id,int x,int y,Action action)
    {
        var b=new Button{Text=text,Name=id,AccessibleName=text,Location=new Point(x,y),Size=new Size(130,30)};
        b.Click+=(_,_)=>action(); return b;
    }
    private static void Field(Control parent,string label,Control input,int x,int y)
    {
        parent.Controls.Add(new Label{Text=label,AutoSize=true,Location=new Point(x,y+3)});
        input.Location=new Point(x,y+25); parent.Controls.Add(input);
    }
    private void AddCustomer()
    {
        if(string.IsNullOrWhiteSpace(name.Text)){SetStatus("Customer name is required.");return;}
        try{
            using var c=Db.Open();
            using var cmd=new MySqlCommand("INSERT INTO customers(full_name,email,phone) VALUES(@n,@e,@p)",c);
            cmd.Parameters.AddWithValue("@n",name.Text.Trim());cmd.Parameters.AddWithValue("@e",email.Text.Trim());
            cmd.Parameters.AddWithValue("@p",phone.Text.Trim());cmd.ExecuteNonQuery();
            name.Clear();email.Clear();phone.Clear();LoadCustomers();SetStatus("Customer added successfully.");
        }catch(Exception ex){SetStatus("Error: "+ex.Message);}
    }
    private void LoadCustomers(string q="")
    {
        try{
            using var c=Db.Open();
            using var cmd=new MySqlCommand("SELECT id AS CustomerID,full_name AS Name,email AS Email,phone AS Phone,created_at AS Created FROM customers WHERE (@q='' OR full_name LIKE @like OR email LIKE @like) ORDER BY id DESC",c);
            cmd.Parameters.AddWithValue("@q",q);cmd.Parameters.AddWithValue("@like","%"+q+"%");
            using var da=new MySqlDataAdapter(cmd);var t=new System.Data.DataTable();da.Fill(t);
            customerGrid.DataSource=t;SetStatus($"{t.Rows.Count} customer record(s) displayed.");
        }catch(Exception ex){SetStatus("Error: "+ex.Message);}
    }
    private void CreateTransaction()
    {
        try{
            using var c=Db.Open();
            using var cmd=new MySqlCommand("INSERT INTO transactions(customer_id,transaction_type,amount,notes) VALUES(@id,@type,@amount,'Created from desktop POC')",c);
            cmd.Parameters.AddWithValue("@id",(int)customerId.Value);cmd.Parameters.AddWithValue("@type",type.Text);
            cmd.Parameters.AddWithValue("@amount",amount.Value);cmd.ExecuteNonQuery();
            LoadTransactions();SetStatus("Transaction created successfully.");
        }catch(Exception ex){SetStatus("Transaction error: "+ex.Message);}
    }
    private void LoadTransactions()
    {
        try{
            using var c=Db.Open();
            using var cmd=new MySqlCommand("SELECT t.id AS TransactionID,t.customer_id AS CustomerID,c.full_name AS Customer,t.transaction_type AS Type,t.amount AS Amount,t.created_at AS Created FROM transactions t JOIN customers c ON c.id=t.customer_id ORDER BY t.id DESC",c);
            using var da=new MySqlDataAdapter(cmd);var t=new System.Data.DataTable();da.Fill(t);transactionGrid.DataSource=t;
        }catch(Exception ex){SetStatus("Error: "+ex.Message);}
    }
    private void SetStatus(string s)=>status.Text=s;
}
