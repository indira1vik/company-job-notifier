from companies.amazon import COMPANY as AMAZON
from companies.apple import COMPANY as APPLE
from companies.base import CompanyDefinition
from companies.spotify import COMPANY as SPOTIFY
from companies.adobe import COMPANY as ADOBE
from companies.oracle import COMPANY as ORACLE
from companies.cerebras import COMPANY as CEREBRAS
from companies.atlassian import COMPANY as ATLASSIAN
from companies.intuit import COMPANY as INTUIT
from companies.paloalto import COMPANY as PALOALTO
from companies.pinterest import COMPANY as PINTEREST
from companies.godaddy import COMPANY as GODADDY
from companies.databricks import COMPANY as DATABRICKS
from companies.snowflake import COMPANY as SNOWFLAKE
from companies.zscaler import COMPANY as ZSCALER
from companies.microsoft import COMPANY as MICROSOFT
from companies.amex import COMPANY as AMEX
from companies.capitalone import COMPANY as CAPITALONE
from companies.netflix import COMPANY as NETFLIX
from companies.stripe import COMPANY as STRIPE
from companies.reddit import COMPANY as REDDIT
from companies.redhat import COMPANY as REDHAT
from companies.yahoo import COMPANY as YAHOO
from companies.disney import COMPANY as DISNEY
from companies.ford import COMPANY as FORD
from companies.intel import COMPANY as INTEL
from companies.paramount import COMPANY as PARAMOUNT
from companies.paypal import COMPANY as PAYPAL
from companies.cisco import COMPANY as CISCO
from companies.dell import COMPANY as DELL
from companies.doordash import COMPANY as DOORDASH
from companies.hp import COMPANY as HP
from companies.ibm import COMPANY as IBM
from companies.jpmc import COMPANY as JPMC
from companies.nvidia import COMPANY as NVIDIA
from companies.samsung import COMPANY as SAMSUNG
from companies.cvs import COMPANY as CVS
from companies.cvs_wd import COMPANY as CVS_WD
from companies.goldman_sachs import COMPANY as GOLDMAN_SACHS
from companies.google import COMPANY as GOOGLE
from companies.lyft import COMPANY as LYFT
from companies.meta import COMPANY as META
from companies.salesforce import COMPANY as SALESFORCE
from companies.uber import COMPANY as UBER
from companies.starbucks import COMPANY as STARBUCKS
from companies.marykay import COMPANY as MARYKAY
from companies.plexus import COMPANY as PLEXUS
from companies.verkada import COMPANY as VERKADA
from companies.barclays import COMPANY as BARCLAYS
from companies.seekout import COMPANY as SEEKOUT
from companies.statestreet import COMPANY as STATESTREET
from companies.workiva import COMPANY as WORKIVA
from companies.voya import COMPANY as VOYA
from companies.mastercard import COMPANY as MASTERCARD
from companies.capitalg import COMPANY as CAPITALG
from companies.whitepages import COMPANY as WHITEPAGES
from companies.comcast import COMPANY as COMCAST
from companies.bytedance import COMPANY as BYTEDANCE
from companies.honeycomb import COMPANY as HONEYCOMB
from companies.accenture import COMPANY as ACCENTURE
from companies.coinbase import COMPANY as COINBASE
from companies.terzo import COMPANY as TERZO
from companies.samsara import COMPANY as SAMSARA
from companies.fanatics import COMPANY as FANATICS
from companies.grafana import COMPANY as GRAFANA
from companies.affirm import COMPANY as AFFIRM
from companies.cloudflare import COMPANY as CLOUDFLARE
from companies.twilio import COMPANY as TWILIO
from companies.tailscale import COMPANY as TAILSCALE
from companies.gitlab import COMPANY as GITLAB
from companies.dropbox import COMPANY as DROPBOX
from companies.mozilla import COMPANY as MOZILLA
from companies.hudl import COMPANY as HUDL
from companies.bestbuy import COMPANY as BESTBUY

COMPANIES: dict[str, CompanyDefinition] = {
    AMAZON.slug: AMAZON,
    APPLE.slug: APPLE,
    CVS.slug: CVS,
    CVS_WD.slug: CVS_WD,
    GOLDMAN_SACHS.slug: GOLDMAN_SACHS,
    GOOGLE.slug: GOOGLE,
    LYFT.slug: LYFT,
    META.slug: META,
    SALESFORCE.slug: SALESFORCE,
    UBER.slug: UBER,
    CISCO.slug: CISCO,
    DELL.slug: DELL,
    DOORDASH.slug: DOORDASH,
    HP.slug: HP,
    IBM.slug: IBM,
    JPMC.slug: JPMC,
    NVIDIA.slug: NVIDIA,
    SAMSUNG.slug: SAMSUNG,
    DISNEY.slug: DISNEY,
    FORD.slug: FORD,
    INTEL.slug: INTEL,
    PARAMOUNT.slug: PARAMOUNT,
    PAYPAL.slug: PAYPAL,
    REDDIT.slug: REDDIT,
    REDHAT.slug: REDHAT,
    YAHOO.slug: YAHOO,
    AMEX.slug: AMEX,
    CAPITALONE.slug: CAPITALONE,
    NETFLIX.slug: NETFLIX,
    MICROSOFT.slug: MICROSOFT,
    DATABRICKS.slug: DATABRICKS,
    SNOWFLAKE.slug: SNOWFLAKE,
    GODADDY.slug: GODADDY,
    SPOTIFY.slug: SPOTIFY,
    ZSCALER.slug: ZSCALER,
    STRIPE.slug: STRIPE,
    PINTEREST.slug: PINTEREST,
    PALOALTO.slug: PALOALTO,
    ADOBE.slug: ADOBE,
    ORACLE.slug: ORACLE,
    CEREBRAS.slug: CEREBRAS,
    ATLASSIAN.slug: ATLASSIAN,
    INTUIT.slug: INTUIT,
    STARBUCKS.slug: STARBUCKS,
    MARYKAY.slug: MARYKAY,
    PLEXUS.slug: PLEXUS,
    VERKADA.slug: VERKADA,
    BARCLAYS.slug: BARCLAYS,
    SEEKOUT.slug: SEEKOUT,
    STATESTREET.slug: STATESTREET,
    WORKIVA.slug: WORKIVA,
    VOYA.slug: VOYA,
    MASTERCARD.slug: MASTERCARD,
    CAPITALG.slug: CAPITALG,
    WHITEPAGES.slug: WHITEPAGES,
    COMCAST.slug: COMCAST,
    BYTEDANCE.slug: BYTEDANCE,
    HONEYCOMB.slug: HONEYCOMB,
    ACCENTURE.slug: ACCENTURE,
    COINBASE.slug: COINBASE,
    TERZO.slug: TERZO,
    SAMSARA.slug: SAMSARA,
    FANATICS.slug: FANATICS,
    GRAFANA.slug: GRAFANA,
    AFFIRM.slug: AFFIRM,
    CLOUDFLARE.slug: CLOUDFLARE,
    TWILIO.slug: TWILIO,
    TAILSCALE.slug: TAILSCALE,
    GITLAB.slug: GITLAB,
    DROPBOX.slug: DROPBOX,
    MOZILLA.slug: MOZILLA,
    HUDL.slug: HUDL,
    BESTBUY.slug: BESTBUY,
}


def get_company(slug: str) -> CompanyDefinition:
    normalized_slug = slug.strip().lower()
    try:
        return COMPANIES[normalized_slug]
    except KeyError as exc:
        supported = ", ".join(sorted(COMPANIES))
        raise ValueError(f"Unsupported company '{slug}'. Supported companies: {supported}") from exc


def list_companies() -> list[str]:
    return sorted(COMPANIES)