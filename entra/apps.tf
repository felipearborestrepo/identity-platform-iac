locals {
  graph_app_id    = "00000003-0000-0000-c000-000000000000"
  graph_user_read = "e1fe6dd8-ba31-4d61-89e7-88639da4683d"
}

data "azuread_client_config" "current" {}

resource "azuread_application" "employee_portal" {
  display_name            = "NovaLab Employee Portal"
  owners                  = [data.azuread_client_config.current.object_id]
  sign_in_audience        = "AzureADMyOrg"
  group_membership_claims = ["SecurityGroup"]


  public_client {
    redirect_uris = ["http://localhost"]
  }

  optional_claims {
    id_token {
      name = "email"
    }
  }

  required_resource_access {
    resource_app_id = local.graph_app_id

    resource_access {
      id   = local.graph_user_read
      type = "Scope"

      required_resource_access {
        resource_app_id = azuread_application.hr_api.client_id

        resource_access {
          id   = random_uuid.hr_api_employees_read.result
          type = "Scope"
        }
      }
    }
  }
}

resource "azuread_service_principal" "employee_portal" {
  client_id                    = azuread_application.employee_portal.client_id
  owners                       = [data.azuread_client_config.current.object_id]
  app_role_assignment_required = true
}

resource "random_uuid" "hr_api_employees_read" {}

resource "azuread_application" "hr_api" {
  display_name            = "NovaLab HR API"
  owners                  = [data.azuread_client_config.current.object_id]
  sign_in_audience        = "AzureADMyOrg"
  group_membership_claims = ["SecurityGroup"]

  api {
    requested_access_token_version = 2
    oauth2_permission_scope {
      id                         = random_uuid.hr_api_employees_read.result
      value                      = "Employees.Read"
      type                       = "User"
      enabled                    = true
      admin_consent_display_name = "Read NovaLab employees"
      admin_consent_description  = "Allows the app to read the NovaLab employee directory on behalf of the signed_in user."
      user_consent_display_name  = "Read NovaLab employees"
      user_consent_description   = "Allows the app to read the NovaLab employee directory on your behalf."
    }
  }

  lifecycle {
    ignore_changes = [identifier_uris]
  }
}

resource "azuread_application_identifier_uri" "hr_api" {
  application_id = azuread_application.hr_api.id
  identifier_uri = "api://${azuread_application.hr_api.client_id}"
}

resource "azuread_service_principal" "hr_api" {
  client_id = azuread_application.hr_api.client_id
  owners    = [data.azuread_client_config.current.object_id]
}