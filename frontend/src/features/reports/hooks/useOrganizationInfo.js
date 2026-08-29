import { useEffect, useState } from "react";
import { getOrganizationInfo } from "../../../api/reportsService.js";

// Module-level cache: the company letterhead doesn't change between
// page navigations within a session, so every report page sharing this
// hook triggers at most one network request total, not one per page visit.
let cachedOrgInfo = null;
let inFlightPromise = null;

export default function useOrganizationInfo() {
  const [orgInfo, setOrgInfo] = useState(cachedOrgInfo);

  useEffect(() => {
    if (cachedOrgInfo) {
      setOrgInfo(cachedOrgInfo);
      return;
    }
    if (!inFlightPromise) {
      inFlightPromise = getOrganizationInfo().catch(() => ({ name: "", address: "", phone: "", email: "" }));
    }
    let isMounted = true;
    inFlightPromise.then((result) => {
      cachedOrgInfo = result;
      if (isMounted) setOrgInfo(result);
    });
    return () => { isMounted = false; };
  }, []);

  return orgInfo;
}
