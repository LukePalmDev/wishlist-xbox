import datetime as dt, unittest
from tracker import price, update
NOW=dt.datetime(2026,12,20,tzinfo=dt.timezone.utc)
def offer(base,sale,actions=("Purchase","Browse","Redeem"),platform="Windows.Xbox"):
    return {"Actions":list(actions),"Conditions":{"ClientConditions":{"AllowedPlatforms":[{"PlatformName":platform}]}},"OrderManagementData":{"Price":{"CurrencyCode":"EUR","MSRP":base,"ListPrice":sale}}}
def product(*offers):
    return {"DisplaySkuAvailabilities":[{"Sku":{"Properties":{"IsTrial":False}},"Availabilities":list(offers)}]}
class Tests(unittest.TestCase):
    def test_percentage_example(self):
        p=price(product(offer(50,10)),NOW)
        self.assertEqual((p["base"],p["sale"],round(p["sale"]/p["base"]*100)),(5000,1000,20))
    def test_subscription_and_pc_excluded(self):
        p=price(product(offer(50,50),offer(50,10,platform="Windows.Desktop"),offer(50,1,("Purchase","Browse"))),NOW)
        self.assertEqual((p["sale"],p["conditional"]),(5000,100))
    def test_catalog_fractional_seconds(self):
        a=offer(50,10);a["Conditions"]["StartDate"]="2026-12-19T00:00:00.0000000Z";a["Conditions"]["EndDate"]="2027-01-08T00:00:00.0000000Z"
        self.assertEqual(price(product(a),NOW)["sale"],1000)
    def test_no_purchase(self):
        self.assertEqual(price(product(offer(50,0,("License","Browse"))),NOW)["status"],"unavailable")
    def test_history_idempotent(self):
        w=[{"id":"TEST","title":"Test","added_order":1}]
        a=update(w,{},{"TEST":product(offer(50,10))},NOW)
        b=update(w,a,{"TEST":product(offer(50,20))},NOW)
        self.assertEqual(len(b["games"][0]["history"]),1)
        c=update(w,b,{},NOW+dt.timedelta(days=1))
        self.assertEqual(len(c["games"][0]["history"]),2)
        self.assertIsNone(c["games"][0]["current"]["sale"])
if __name__=="__main__":unittest.main()
