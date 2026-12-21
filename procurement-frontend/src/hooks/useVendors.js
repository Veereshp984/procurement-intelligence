import { useEffect, useState } from "react";
import { getSessionVendors } from "../api/vendorApi";


function useVendors() {
    const [vendors, setVendors] = useState([])
    const [isLoading, setIsLoading] = useState(false)
    const [error, setError] = useState(null)


    async function fetchVendors(sessionId) {
        setIsLoading(true);
        setError(null);

        try {
            const data = await getSessionVendors(sessionId);
            setVendors(data);
        }catch(err){
            console.error("Vendor API Error:", err);

            setError(
                err.response?.data?.detail || "Failed to fetch vendors."
            );
        }finally {
            setIsLoading(false);
        }

    }

    return {
        vendors,
        isLoading,
        error,
        fetchVendors,

    };
}

export default useVendors