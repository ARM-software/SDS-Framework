

# File sds.txt

[**File List**](files.md) **>** [**sds.txt**](sds_8txt.md)

[Go to the documentation of this file](sds_8txt.md)


```C++
/*=======0=========1=========2=========3=========4=========5=========6=========7=========8=========9=========0=========1====*/

















}

status = sdsRead(read_id, &timeslot, NULL, 0U);
if (status == 0) {
  /* Empty block read successfully; timeslot identifies the block. */
} else if (status < 0) {
  /* Handle SDS_NO_DATA, SDS_EOS, or another error. */
}
\endcode

Thread safety is ensured by allowing only a single thread to read from a given stream at a time.
However, multiple threads can concurrently read from different streams, enabling parallel operations across multiple streams.
*/





// end group SDS_Stream_Interface


/*=======0=========1=========2=========3=========4=========5=========6=========7=========8=========9=========0=========1====*/










// end group SDSIO_Client_Interface
```


