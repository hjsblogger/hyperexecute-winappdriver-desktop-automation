
using System;
using System.Drawing;
using System.Security.Cryptography;
using System.Text;
using System.Windows.Forms;
using MySqlConnector;

namespace CustomerManagementApp;

public sealed class LoginForm : Form
{
    private readonly TextBox user = new()
    {
        Name = "txtUsername",
        AccessibleName = "Username",
        Width = 210
    };

    private readonly TextBox pass = new()
    {
        Name = "txtPassword",
        AccessibleName = "Password",
        Width = 210,
        UseSystemPasswordChar = true
    };

    private readonly Label message = new()
    {
        Name = "lblLoginStatus",
        AutoSize = true,
        ForeColor = Color.Firebrick
    };

    public LoginForm()
    {
        Text = "Customer Management System - Login";
        Name = "LoginForm";

        StartPosition = FormStartPosition.CenterScreen;
        ClientSize = new Size(390, 250);

        Controls.Add(new Label
        {
            Text = "Customer Management System",
            AutoSize = true,
            Font = new Font("Segoe UI", 14, FontStyle.Bold),
            Location = new Point(35, 25)
        });

        Controls.Add(new Label
        {
            Text = "Username",
            AutoSize = true,
            Location = new Point(40, 85)
        });

        user.Location = new Point(140, 80);
        Controls.Add(user);

        Controls.Add(new Label
        {
            Text = "Password",
            AutoSize = true,
            Location = new Point(40, 125)
        });

        pass.Location = new Point(140, 120);
        Controls.Add(pass);

        var login = new Button
        {
            Text = "Login",
            Name = "btnLogin",
            AccessibleName = "Login",
            Location = new Point(140, 165),
            Width = 100
        };

        login.Click += (_, _) => Authenticate();

        AcceptButton = login;
        Controls.Add(login);

        message.Location = new Point(35, 210);
        Controls.Add(message);
    }

    private void Authenticate()
    {
        try
        {
            using var c = Db.Open();

            // Calculate SHA-256 hash of entered password
            var enteredHash = Convert.ToHexString(
                SHA256.HashData(
                    Encoding.UTF8.GetBytes(pass.Text)
                )
            ).ToLowerInvariant();

            message.ForeColor = Color.DarkBlue;
            message.Text = "Checking login...";

            Application.DoEvents();

            // Retrieve user details from database
            using var cmd = new MySqlCommand(
                @"SELECT full_name, is_active, password_hash
                  FROM users
                  WHERE username = @u", c);

            cmd.Parameters.AddWithValue(
                "@u",
                user.Text.Trim()
            );

            using var reader = cmd.ExecuteReader();

            // Check whether username exists
            if (!reader.Read())
            {
                message.ForeColor = Color.Firebrick;
                message.Text = "Username not found.";
                return;
            }

            string fullName = reader.GetString("full_name");
            int isActive = reader.GetInt32("is_active");
            string storedHash = reader.GetString("password_hash");

            reader.Close();

            // Verify password hash
            if (!string.Equals(
                storedHash,
                enteredHash,
                StringComparison.OrdinalIgnoreCase))
            {
                message.ForeColor = Color.Firebrick;
                message.Text = "Password hash mismatch.";
                return;
            }

            // Verify account status
            if (isActive != 1)
            {
                message.ForeColor = Color.Firebrick;
                message.Text = "User account is inactive.";
                return;
            }

            // Authentication successful
            message.ForeColor = Color.DarkGreen;
            message.Text = "Login successful!";

            Application.DoEvents();

            Hide();

            using var main = new MainForm(fullName);
            main.ShowDialog();

            Close();
        }
        catch (Exception ex)
        {
            message.ForeColor = Color.Firebrick;
            message.Text = "Database connection failed: " + ex.Message;
        }
    }
}
